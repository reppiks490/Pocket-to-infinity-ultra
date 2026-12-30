#!/usr/bin/env python3
"""Muse local Pocket to Infinity CLI: search index + execute bound routes via MCP stdio.
Usage:
  pocket.py counts
  pocket.py search <query> [--kind local|remote|tool|...] [--limit N]
  pocket.py get <exact-name>
  pocket.py routes <query>
  pocket.py execute <route> '<json-arguments>' [--plan]
  pocket.py invoke <idx|name> [--run] [--timeout SECONDS] [-- entrypoint-args...]
    --run executes the activated venv smoke entrypoint (wave1 activated_venv
    and U1+ python_venv registry shapes) with a scrubbed env; quarantined /
    blocked / non-venv items are refused with the exact registry blocker.
    Exit codes: 0 ok/info, 2 ambiguous name, 3 refused, 4 entrypoint broken,
    124 timeout, otherwise the entrypoint's own exit code.
"""
import argparse
import hashlib
import json
import math
import os
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path
ROOT = Path(__file__).resolve().parent
DB = ROOT / "index" / "catalog.sqlite"
APP = ROOT / "app"
ACTIVATED = ROOT / "activated"
MAX_CAPTURE_BYTES = 4 * 1024 * 1024
SAFE_ENV = {
    "PATH": "/usr/local/bin:/usr/bin:/bin",
    "HOME": "/home/pocket",
    "LANG": "C.UTF-8",
    "TMPDIR": "/tmp",
    "XDG_CACHE_HOME": "/home/pocket/.cache",
    "PYTHONNOUSERSITE": "1",
    "PYTHONDONTWRITEBYTECODE": "1",
}

def rows(sql, args=()):
    # Read-only + busy timeout: never clobber/lock out a concurrent registry
    # writer (activation waves flip rows while invoke reads).
    if not DB.is_file():
        raise RuntimeError(
            f"Pocket registry is missing at {DB}. Restore the archive body with python3 restore.py first."
        )
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=30)
    c.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in c.execute(sql, args)]
    finally:
        c.close()

def parse_entrypoints(rec):
    try:
        ep = json.loads(rec.get("entrypoint") or "[]")
    except Exception:
        return []
    if isinstance(ep, dict):
        return [ep]
    return ep if isinstance(ep, list) else []

def venv_entrypoint(rec):
    """Normalized activated-venv entrypoint, or None.

    Accepts wave1 {type:activated_venv,name,venv_python,smoke,home} and
    U1+ {type:python_venv,package,python,smoke,lockfile,wave}. Paths must
    resolve under activated/ so a registry row can never point exec at an
    arbitrary binary/script.
    """
    for e in parse_entrypoints(rec):
        if not isinstance(e, dict):
            continue
        if e.get("type") not in ("activated_venv", "python_venv"):
            continue
        py = e.get("python") or e.get("venv_python")
        smoke = e.get("smoke") or e.get("script")
        name = e.get("name") or e.get("package") or e.get("dir")
        if not isinstance(py, str) or not isinstance(smoke, str) or not py or not smoke:
            return {"broken": "venv entrypoint missing python/smoke", "raw": e}
        # Registry paths may be absolute (Muse archive) or project-relative
        # (portable restore). Keep the named path under activated/ even though
        # a normal venv interpreter symlink resolves to the system Python.
        act_root = Path(os.path.abspath(ACTIVATED))
        py_raw, smoke_raw = Path(py), Path(smoke)
        py_p = Path(os.path.abspath(py_raw if py_raw.is_absolute() else ROOT / py_raw))
        smoke_p = Path(os.path.abspath(smoke_raw if smoke_raw.is_absolute() else ROOT / smoke_raw))
        act_dir = smoke_p.parent
        try:
            py_p.relative_to(act_root)
            smoke_p.relative_to(act_root)
            act_dir.relative_to(act_root)
        except Exception:
            return {"broken": "venv entrypoint path outside activated/; refusing",
                    "raw": e}
        try:
            act_real = act_dir.resolve(strict=True)
            act_real.relative_to(act_root.resolve(strict=True))
            if smoke_p.is_symlink() or not smoke_p.is_file():
                return {"broken": "smoke entrypoint missing or symlinked; refusing", "raw": e}
            smoke_real = smoke_p.resolve(strict=True)
            smoke_real.relative_to(act_root.resolve(strict=True))
            py_parent_real = py_p.parent.resolve(strict=True)
            py_parent_real.relative_to(act_root.resolve(strict=True))
            py_real = py_p.resolve(strict=True)
            if not re.fullmatch(r"python(?:[0-9]+(?:\.[0-9]+)*)?", py_real.name):
                return {"broken": "venv interpreter does not resolve to a Python executable; refusing", "raw": e}
            if not py_p.is_file() or not os.access(py_p, os.X_OK):
                return {"broken": "venv interpreter missing or not executable", "raw": e}
        except Exception:
            return {"broken": "venv entrypoint symlink/path escapes activated/ or is missing; refusing",
                    "raw": e}
        home_raw = e.get("home")
        home_p = Path(home_raw) if isinstance(home_raw, str) and home_raw else act_dir / "home"
        if not home_p.is_absolute():
            home_p = act_dir / home_p
        home_p = Path(os.path.abspath(home_p))
        try:
            home_p.relative_to(act_dir)
            if home_p.is_symlink():
                raise ValueError("symlinked home")
            if home_p.exists():
                home_p.resolve(strict=True).relative_to(act_real)
        except Exception:
            return {"broken": "entrypoint HOME escapes activated item or is symlinked; refusing", "raw": e}
        return {"name": name or act_dir.name, "python": str(py_p),
                "smoke": str(smoke_p), "dir": str(act_dir),
                "home": str(home_p),
                "type": e.get("type"), "wave": e.get("wave"),
                "package": e.get("package"), "pinned": e.get("pinned"),
                "lockfile": e.get("lockfile")}
    return None

def invoke_refusal(rec, reason):
    return {"refused": True, "reason": reason,
            "invoke_status": rec.get("invoke_status"),
            "blocker": rec.get("blocker"),
            "entrypoint_types": [e.get("type") for e in parse_entrypoints(rec)
                                 if isinstance(e, dict)]}

def _sandbox_command(act, bwrap):
    """Build a fail-closed Linux sandbox for a smoke-only invocation."""
    act_dir = Path(act["dir"])
    py_rel = Path(act["python"]).relative_to(act_dir)
    smoke_rel = Path(act["smoke"]).relative_to(act_dir)
    cmd = [bwrap, "--die-with-parent", "--unshare-net", "--unshare-pid",
           "--unshare-ipc", "--unshare-uts", "--cap-drop", "ALL"]
    # Expose only the read-only OS runtime and the selected activation tree.
    # The caller's home, credentials, sockets, and other project files are not
    # mounted into the sandbox.
    for host in ("/usr", "/etc"):
        if Path(host).is_dir():
            cmd += ["--ro-bind", host, host]
    for host in ("/bin", "/sbin", "/lib", "/lib64"):
        p = Path(host)
        if p.is_symlink():
            cmd += ["--symlink", os.readlink(host), host]
        elif p.exists():
            cmd += ["--ro-bind", host, host]
    cmd += ["--proc", "/proc", "--dev", "/dev",
            "--dir", "/work", "--ro-bind", str(act_dir), "/work",
            "--dir", "/home", "--dir", "/home/pocket",
            "--bind", act["home"], "/home/pocket",
            "--bind", act["tmp"], "/tmp", "--clearenv"]
    for key, value in SAFE_ENV.items():
        cmd += ["--setenv", key, value]
    cmd += ["--chdir", "/work", "--", str(Path("/work") / py_rel),
            str(Path("/work") / smoke_rel)]
    return cmd


def _set_child_limits(timeout):
    # Resource limits apply to the sandbox process and every child it starts.
    import resource
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_CAPTURE_BYTES, MAX_CAPTURE_BYTES))
    resource.setrlimit(resource.RLIMIT_NOFILE, (128, 128))
    cpu = max(1, math.ceil(timeout) + 1)
    resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 1))


def _file_digest(file_obj):
    file_obj.flush()
    size = os.fstat(file_obj.fileno()).st_size
    file_obj.seek(0)
    digest = hashlib.sha256()
    remaining = min(size, MAX_CAPTURE_BYTES)
    while remaining:
        block = file_obj.read(min(65536, remaining))
        if not block:
            break
        digest.update(block)
        remaining -= len(block)
    return size, digest.hexdigest()


def run_venv_entrypoint(act, extra_args, timeout):
    if extra_args:
        return {"refused": True, "reason": "smoke entrypoints accept no caller arguments",
                "exit_code": 3}
    try:
        timeout = float(timeout)
    except (TypeError, ValueError):
        timeout = math.nan
    if not math.isfinite(timeout) or timeout <= 0 or timeout > 3600:
        return {"refused": True, "reason": "timeout must be finite and between 0 and 3600 seconds",
                "exit_code": 3}
    bwrap = shutil.which("bwrap", path=SAFE_ENV["PATH"])
    if not bwrap:
        return {"refused": True, "reason": "bubblewrap is required for network-isolated smoke execution",
                "exit_code": 3}
    home, tmp = Path(act["home"]), Path(act["dir"]) / "tmp"
    for directory in (home, tmp):
        if directory.is_symlink():
            return {"refused": True, "reason": f"sandbox directory is a symlink: {directory}",
                    "exit_code": 3}
        try:
            directory.mkdir(parents=True, exist_ok=True)
            directory.resolve(strict=True).relative_to(Path(act["dir"]).resolve(strict=True))
        except Exception:
            return {"refused": True, "reason": f"sandbox directory is unavailable or escapes activated item: {directory}",
                    "exit_code": 3}
    # The outer and inner environments contain only explicit non-secret values.
    cmd = _sandbox_command({**act, "tmp": str(tmp)}, bwrap)
    t0 = time.monotonic()
    try:
        with tempfile.TemporaryFile(dir=tmp, mode="w+b") as stdout, \
             tempfile.TemporaryFile(dir=tmp, mode="w+b") as stderr:
            p = subprocess.Popen(cmd, cwd=act["dir"], env=SAFE_ENV,
                                 stdin=subprocess.DEVNULL,
                                 stdout=stdout, stderr=stderr,
                                 start_new_session=True,
                                 preexec_fn=lambda: _set_child_limits(timeout))
            timed_out = False
            try:
                p.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except Exception:
                    p.kill()
                p.wait()
            stdout_bytes, stdout_sha = _file_digest(stdout)
            stderr_bytes, stderr_sha = _file_digest(stderr)
    except (OSError, subprocess.SubprocessError) as exc:
        return {"refused": True, "reason": f"sandbox could not start: {exc.__class__.__name__}",
                "exit_code": 3}
    try:
        entrypoint_sha = hashlib.sha256(Path(act["smoke"]).read_bytes()).hexdigest()
    except OSError:
        entrypoint_sha = None
    code = 124 if timed_out else (128 + abs(p.returncode) if p.returncode < 0 else p.returncode)
    return {"exit_code": code,
            "timed_out": timed_out, "timeout_seconds": timeout,
            "duration_seconds": round(time.monotonic() - t0, 3),
            "runner": "bubblewrap", "network_isolated": True,
            "trading_authorized": False, "external_actions": False,
            "filesystem": "read-only activated item; private activated HOME/TMPDIR",
            "entrypoint_sha256": entrypoint_sha,
            "env_keys": sorted(SAFE_ENV), "stdout_bytes": stdout_bytes,
            "stdout_sha256": stdout_sha, "stdout_truncated": stdout_bytes >= MAX_CAPTURE_BYTES,
            "stderr_bytes": stderr_bytes, "stderr_sha256": stderr_sha,
            "stderr_truncated": stderr_bytes >= MAX_CAPTURE_BYTES}

def mcp_call(tool, arguments):
    msgs = [
        {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"muse-pocket-cli","version":"1.0"}}},
        {"jsonrpc":"2.0","method":"notifications/initialized"},
        {"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":tool,"arguments":arguments}},
    ]
    import os
    env = {"PATH":"/usr/local/bin:/usr/bin:/bin","HOME":str(Path.home()),"LANG":"C.UTF-8"}
    for k in ("HTTPS_PROXY","HTTP_PROXY","NO_PROXY","ALL_PROXY","https_proxy","http_proxy","no_proxy","all_proxy","SSL_CERT_FILE","SSL_CERT_DIR"):
        if k in os.environ: env[k] = os.environ[k]
    p = subprocess.run([sys.executable,"-I","-B",str(APP/"MCPLaunch.py")], cwd=APP, env=env,
                       input="\n".join(json.dumps(m) for m in msgs)+"\n",
                       capture_output=True, text=True, timeout=60)
    for line in p.stdout.splitlines():
        try: r = json.loads(line)
        except Exception: continue
        if r.get("id") == 2:
            res = r.get("result", {})
            text = res.get("content",[{}])[0].get("text","") if res.get("content") else ""
            try: return json.loads(text)
            except Exception: return {"raw": text, "isError": res.get("isError")}
    return {"error":"no MCP response","stderr":p.stderr[-500:],"stdout":p.stdout[-500:]}

def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("counts")
    sub.add_parser("refs")
    s = sub.add_parser("search"); s.add_argument("query"); s.add_argument("--kind"); s.add_argument("--limit",type=int,default=10)
    g = sub.add_parser("get"); g.add_argument("name")
    r = sub.add_parser("routes"); r.add_argument("query"); r.add_argument("--limit",type=int,default=20)
    e = sub.add_parser("execute"); e.add_argument("route"); e.add_argument("arguments"); e.add_argument("--plan",action="store_true")
    iv = sub.add_parser("invoke"); iv.add_argument("id"); iv.add_argument("rest",nargs=argparse.REMAINDER,help="[--run] [--timeout SECONDS] [-- entrypoint-args...]")
    rl = sub.add_parser("routes-list"); rl.add_argument("--invocable",action="store_true"); rl.add_argument("--kind"); rl.add_argument("--limit",type=int,default=50)
    a = ap.parse_args()
    if a.cmd == "counts":
        out = {r["kind"]:r["n"] for r in rows("SELECT kind,count(*) n FROM records GROUP BY kind ORDER BY n DESC")}
        out["total"] = sum(out.values()); out["executable"] = out.get("local",0)+out.get("remote",0)
        out["references"] = out["total"]-out["executable"]; print(json.dumps(out,indent=1))
    elif a.cmd == "refs":
        print(json.dumps(rows("SELECT class,installed_status,count(*) n FROM ref_install GROUP BY class,installed_status"),indent=1))
    elif a.cmd == "search":
        q = f"%{a.query}%"
        sql = "SELECT records.idx,records.kind AS kind,records.name AS name,records.description,records.origin,records.url,records.status,ref_install.class AS ref_class,ref_install.installed_status,invoke_registry.invoke_status,invoke_registry.installed_path,invoke_registry.blocker FROM records LEFT JOIN ref_install ON ref_install.idx=records.idx LEFT JOIN invoke_registry ON invoke_registry.idx=records.idx WHERE (records.name LIKE ? OR records.description LIKE ? OR records.origin LIKE ?)"
        args=[q,q,q]
        if a.kind: sql += " AND records.kind=?"; args.append(a.kind)
        sql += " ORDER BY CASE records.kind WHEN 'local' THEN 0 WHEN 'remote' THEN 1 ELSE 2 END, records.idx LIMIT ?"; args.append(a.limit)
        print(json.dumps(rows(sql,args),indent=1))
    elif a.cmd == "get":
        print(json.dumps(rows("SELECT * FROM records WHERE name=?", (a.name,)),indent=1))
    elif a.cmd == "routes":
        print(json.dumps(mcp_call("pocket_execution_routes",{"query":a.query,"limit":a.limit}),indent=1)[:8000])
    elif a.cmd == "invoke":
        # Manual parse of REMAINDER keeps --run and --timeout available after
        # the route selector. Smoke scripts are fixed and accept no caller
        # arguments, so they cannot be switched into a live/action mode.
        a.run, a.timeout, a.args = False, 300.0, []
        rest = list(a.rest); i = 0
        invalid_timeout = None
        while i < len(rest):
            t = rest[i]
            if t == "--":
                a.args += rest[i+1:]; break
            elif t == "--run":
                a.run = True
            elif t == "--timeout" and i + 1 < len(rest):
                i += 1
                try:
                    a.timeout = float(rest[i])
                except ValueError:
                    invalid_timeout = "timeout must be a number"
            elif t.startswith("--timeout="):
                try:
                    a.timeout = float(t.split("=", 1)[1])
                except ValueError:
                    invalid_timeout = "timeout must be a number"
            else:
                a.args.append(t)
            i += 1
        if invalid_timeout or not math.isfinite(a.timeout) or a.timeout <= 0 or a.timeout > 3600:
            print(json.dumps({"refused": True, "reason": invalid_timeout or
                              "timeout must be finite and between 0 and 3600 seconds"}, indent=1))
            sys.exit(2)
        if a.run and a.args:
            print(json.dumps({"refused": True,
                              "reason": "smoke entrypoints accept no caller arguments"}, indent=1))
            sys.exit(3)
        if a.id.isdigit():
            found = rows("SELECT * FROM invoke_registry WHERE idx=?", (int(a.id),))
        else:
            found = rows("SELECT * FROM invoke_registry WHERE name=? ORDER BY idx", (a.id,))
        if not found:
            if a.run:
                print(json.dumps({"refused": True,
                                  "reason": "route is not in invoke_registry; use pocket.py execute for a bound route"}, indent=1))
                sys.exit(3)
            # Bound local/remote route: return a plan, never silently execute.
            print(json.dumps(mcp_call("pocket_execute",{"route":a.id,"arguments":{},"mode":"plan"}),indent=1)); return
        rec = found[0]
        act = venv_entrypoint(rec)
        runnable = bool(act and not act.get("broken")
                        and str(rec.get("invoke_status","")).startswith("invocable_now")
                        and rec.get("invoke_status") != "invocable_now_muse_native_or_connected")
        out = {"record":rec,"invoke_command":f"pocket.py invoke {rec['idx']} --run",
               "exec":{"runnable":runnable,"entrypoint":act},
               "note":"--run executes only an activated venv smoke entrypoint (scrubbed env, offline/synthetic). Quarantined/blocked/non-venv items are refused with the exact registry blocker; invocable_now_muse_native_or_connected and public_api_no_key items route via Muse native/connected or public API, not venv exec."}
        if len(found) > 1:
            out["name_matches"] = [{"idx":r["idx"],"invoke_status":r["invoke_status"]} for r in found]
        if a.run:
            extra = a.args
            if len(found) > 1 and len({(r["invoke_status"], r.get("entrypoint")) for r in found}) > 1:
                out["run_refusal"] = invoke_refusal(rec, "ambiguous name matches multiple registry records with different status/entrypoint; invoke by idx")
                out["run_error"] = out["run_refusal"]["reason"]
                print(json.dumps(out,indent=1)); sys.exit(2)
            if not runnable:
                if act and act.get("broken"):
                    reason = act["broken"]
                elif rec.get("invoke_status") == "invocable_now_muse_native_or_connected":
                    reason = "invocable via Muse native/connected implementation, no activated venv entrypoint to exec"
                elif rec.get("invoke_status") == "public_api_no_key":
                    reason = "invocable via public API (no key), no activated venv entrypoint to exec"
                elif str(rec.get("invoke_status","")).startswith("invocable_now"):
                    reason = "marked invocable_now but has no activated venv entrypoint (use pocket.py routes/execute for bound routes)"
                else:
                    reason = "not activated/invocable; refusing to run quarantined/blocked item"
                out["run_refusal"] = invoke_refusal(rec, reason)
                out["run_error"] = reason
                print(json.dumps(out,indent=1))
                sys.exit(4 if (act and act.get("broken")) else 3)
            missing = [p for p in (act["python"], act["smoke"]) if not Path(p).exists()]
            if missing or not os.access(act["python"], os.X_OK):
                out["run_refusal"] = invoke_refusal(rec, f"activated entrypoint missing/not executable: {missing or act['python']}")
                out["run_error"] = out["run_refusal"]["reason"]
                print(json.dumps(out,indent=1)); sys.exit(4)
            out["run"] = run_venv_entrypoint(act, extra, a.timeout)
            if out["run"].get("refused"):
                out["run_refusal"] = invoke_refusal(rec, out["run"]["reason"])
                out["run_error"] = out["run"]["reason"]
            print(json.dumps(out,indent=1))
            sys.exit(out["run"]["exit_code"])
        print(json.dumps(out,indent=1))
    elif a.cmd == "routes-list":
        sql="SELECT idx,kind,name,invoke_status,installed_path,blocker FROM invoke_registry WHERE 1=1"; args=[]
        if a.invocable: sql+=" AND (invoke_status LIKE 'invocable_now%' OR invoke_status='public_api_no_key')"
        if a.kind: sql+=" AND kind=?"; args.append(a.kind)
        sql+=" ORDER BY idx LIMIT ?"; args.append(a.limit)
        print(json.dumps(rows(sql,args),indent=1))
    elif a.cmd == "execute":
        print(json.dumps(mcp_call("pocket_execute",{"route":a.route,"arguments":json.loads(a.arguments),
              "mode":"plan" if a.plan else "execute"}),indent=1))

if __name__ == "__main__":
    try:
        main()
    except RuntimeError as exc:
        print(json.dumps({"error": str(exc), "error_type": "registry_unavailable"}, indent=1))
        sys.exit(5)
