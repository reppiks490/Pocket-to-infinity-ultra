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
import argparse, json, os, signal, sqlite3, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent
DB = ROOT / "index" / "catalog.sqlite"
APP = ROOT / "app"
ACTIVATED = ROOT / "activated"

def rows(sql, args=()):
    # Read-only + busy timeout: never clobber/lock out a concurrent registry
    # writer (activation waves flip rows while invoke reads).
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
        if not py or not smoke:
            return {"broken": "venv entrypoint missing python/smoke", "raw": e}
        # Lexical containment (abspath, not resolve): venv/bin/python is a
        # symlink to the system interpreter, so resolved paths legitimately
        # escape activated/; the registry-named path must not.
        py_p = Path(os.path.abspath(py)); smoke_p = Path(os.path.abspath(smoke))
        act_dir = smoke_p.parent
        try:
            py_p.relative_to(ACTIVATED)
            smoke_p.relative_to(ACTIVATED)
            act_dir.relative_to(ACTIVATED)
        except Exception:
            return {"broken": "venv entrypoint path outside activated/; refusing",
                    "raw": e}
        return {"name": name or act_dir.name, "python": str(py_p),
                "smoke": str(smoke_p), "dir": str(act_dir),
                "home": e.get("home") or str(act_dir / "home"),
                "type": e.get("type"), "wave": e.get("wave"),
                "package": e.get("package"), "pinned": e.get("pinned")}
    return None

def invoke_refusal(rec, reason):
    return {"refused": True, "reason": reason,
            "invoke_status": rec.get("invoke_status"),
            "blocker": rec.get("blocker"),
            "entrypoint_types": [e.get("type") for e in parse_entrypoints(rec)
                                 if isinstance(e, dict)]}

def run_venv_entrypoint(act, extra_args, timeout):
    home, tmp = Path(act["home"]), Path(act["dir"]) / "tmp"
    home.mkdir(parents=True, exist_ok=True)
    tmp.mkdir(parents=True, exist_ok=True)
    # Scrubbed env: no API keys/tokens/proxies inherited (OpenBB harvests
    # *_API_KEY; ccxt/alpaca/litellm key paths stay gated). TMPDIR/HOME on
    # home disk, never the 512M /tmp tmpfs.
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(home),
           "LANG": "C.UTF-8", "TMPDIR": str(tmp),
           "XDG_CACHE_HOME": str(home / ".cache"),
           "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    cmd = [act["python"], act["smoke"]] + list(extra_args)
    t0 = time.monotonic()
    p = subprocess.Popen(cmd, cwd=act["dir"], env=env,
                         stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True, start_new_session=True)
    timed_out = False
    try:
        stdout, stderr = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except Exception:
            p.kill()
        stdout, stderr = p.communicate()
    return {"exit_code": 124 if timed_out else p.returncode,
            "timed_out": timed_out, "timeout_seconds": timeout,
            "duration_seconds": round(time.monotonic() - t0, 3),
            "command": cmd, "cwd": act["dir"],
            "env_keys": sorted(env), "home": str(home), "tmpdir": str(tmp),
            "stdout": (stdout or "")[-4000:], "stderr": (stderr or "")[-2000:]}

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
        # Manual parse of REMAINDER: argparse nargs=* cannot take trailing
        # entrypoint args after --run/--timeout.
        a.run, a.timeout, a.args = False, 300.0, []
        rest = list(a.rest); i = 0
        while i < len(rest):
            t = rest[i]
            if t == "--":
                a.args += rest[i+1:]; break
            elif t == "--run":
                a.run = True
            elif t == "--timeout" and i + 1 < len(rest):
                i += 1; a.timeout = float(rest[i])
            elif t.startswith("--timeout="):
                a.timeout = float(t.split("=", 1)[1])
            else:
                a.args.append(t)
            i += 1
        if a.id.isdigit():
            found = rows("SELECT * FROM invoke_registry WHERE idx=?", (int(a.id),))
        else:
            found = rows("SELECT * FROM invoke_registry WHERE name=? ORDER BY idx", (a.id,))
        if not found:
            # bound local/remote route?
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
        try:
            arguments = json.loads(a.arguments)
        except json.JSONDecodeError:
            ap.error("execute arguments must be valid JSON")
        if not isinstance(arguments, dict):
            ap.error("execute arguments must be a JSON object")
        print(json.dumps(mcp_call("pocket_execute",{"route":a.route,"arguments":arguments,
              "mode":"plan" if a.plan else "execute"}),indent=1))

if __name__ == "__main__": main()
