#!/usr/bin/env python3
"""MCP smoke lane wave4+5 STATIC_ONLY (Da approved 'Keep going' 2026-12-31
00:01 CT, exact sandboxed offline initialize/tools-list question).
Isolated venv on home disk / node --ignore-scripts, wheel-only pip,
scrubbed env no API keys, smoke in run-sandboxed (no network), no real
service calls. Downloaded trees inspected, copied (never run in place)
to activated/<slug>/app. PASS = initialize + tools/list (>=1 tool)
offline in sandbox (mcpo: proxy synthetic downstream, OpenAPI paths).
Registry flip is a separate single-writer step.
"""
import json, os, re, shutil, subprocess, sys, tarfile, time, urllib.request, hashlib, base64
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
DL = ROOT / "references/downloads"
ACT = ROOT / "activated"

SMOKE = '''#!/usr/bin/env python3
import json, os, subprocess, sys, threading
BASE = os.path.dirname(os.path.abspath(__file__))
CMD = __CMD__
NAME = __NAME__
QUAL = __QUAL__
env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": os.path.join(BASE, "home"),
        "LANG": "C.UTF-8", "TMPDIR": os.path.join(BASE, "tmp"),
        "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONPATH": os.path.join(BASE, "app")}
for _k in ("HOME", "TMPDIR"):
    try:
        os.makedirs(env[_k], exist_ok=True)
        _probe = os.path.join(env[_k], ".wprobe"); open(_probe, "w").close(); os.remove(_probe)
    except Exception:
        env[_k] = "/tmp/pocket-smoke-" + _k.lower(); os.makedirs(env[_k], exist_ok=True)
PRE = __PRE__
for _pre in PRE:
    _pc = [c.replace("{BASE}", BASE).replace("{PY}", sys.executable) for c in _pre]
    _r = subprocess.run(_pc, cwd=os.path.join(BASE, "app"), env=env,
                        capture_output=True, text=True, timeout=120)
    print("PRE", _pc, "rc", _r.returncode, (_r.stdout + _r.stderr)[-300:].replace(chr(10), " | "))
cmd = [c.replace("{BASE}", BASE).replace("{PY}", sys.executable) for c in CMD]
p = subprocess.Popen(cmd, cwd=os.path.join(BASE, "app"), env=env,
                     stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                     stderr=subprocess.PIPE, text=True, start_new_session=True)
msgs = [
 {"jsonrpc": "2.0", "id": 1, "method": "initialize",
   "params": {"protocolVersion": "2025-03-26", "capabilities": {},
               "clientInfo": {"name": "pocket-smoke", "version": "1.0"}}},
 {"jsonrpc": "2.0", "method": "notifications/initialized"},
 {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}]
out = {}; lines = []
def reader():
    for line in p.stdout:
        lines.append(line.strip())
        try:
            r = json.loads(line)
        except Exception:
            continue
        if r.get("id") in (1, 2):
            out[r["id"]] = r
t = threading.Thread(target=reader, daemon=True); t.start()
try:
    for m in msgs:
        p.stdin.write(json.dumps(m) + "\\n"); p.stdin.flush()
    t.join(timeout=45)
finally:
    try:
        import signal; os.killpg(p.pid, signal.SIGKILL)
    except Exception:
        pass
err = ""
try:
    err = p.stderr.read()[-1500:]
except Exception:
    pass
init = out.get(1, {}).get("result", {})
tools = out.get(2, {}).get("result", {}).get("tools", [])
names = [x.get("name") for x in tools if isinstance(x, dict)]
assert init, ("no initialize result", lines[-5:], err)
assert names, ("no tools", out.get(2), lines[-5:], err)
print("PASS", NAME, "serverInfo", init.get("serverInfo"),
      "protocol", init.get("protocolVersion"), "tools", len(names), names[:20])
print("QUALIFICATION:", QUAL)
'''

MCPO_SMOKE = '''#!/usr/bin/env python3
import json, os, socket, subprocess, sys, time, urllib.request
BASE = os.path.dirname(os.path.abspath(__file__))
env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": os.path.join(BASE, "home"),
       "LANG": "C.UTF-8", "TMPDIR": os.path.join(BASE, "tmp"),
       "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1",
       "PYTHONPATH": os.path.join(BASE, "app")}
os.makedirs(env["HOME"], exist_ok=True); os.makedirs(env["TMPDIR"], exist_ok=True)
s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
cmd = [sys.executable, "-c", "from mcpo import app; app()",
       "--host", "127.0.0.1", "--port", str(port), "--",
       sys.executable, os.path.join(BASE, "downstream.py")]
p = subprocess.Popen(cmd, cwd=os.path.join(BASE, "app"), env=env,
                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                     text=True, start_new_session=True)
spec = None; last = ""
try:
    for _ in range(60):
        if p.poll() is not None:
            break
        try:
            with urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/openapi.json", timeout=3) as r:
                spec = json.loads(r.read())
            break
        except Exception as e:
            last = str(e); time.sleep(1)
finally:
    try:
        import signal; os.killpg(p.pid, signal.SIGKILL)
    except Exception:
        pass
out = ""
try:
    out = p.stdout.read()[-1500:]
except Exception:
    pass
paths = sorted((spec or {}).get("paths", {}))
assert spec and any("pocket_add" in x for x in paths), (paths, last, out)
print("PASS open-webui/mcpo proxy OpenAPI paths", paths)
print("QUALIFICATION: MCP-to-OpenAPI proxy verified offline against a synthetic downstream MCP server (pocket_add); real use needs a downstream MCP server command; MCPO_API_KEY optional, none used")
'''

DOWNSTREAM = '''from mcp.server.fastmcp import FastMCP
mcp = FastMCP("pocket-synthetic")
@mcp.tool()
def pocket_add(a: int, b: int) -> int:
    return a + b
if __name__ == "__main__":
    mcp.run()
'''

# slug, idx, name, kind, src_rel_copies[(src,dst)], deps, cmd, qual, extra
CANDS = [
 dict(slug="duckduckgo-mcp-server", idx=16473, name="nickclyde/duckduckgo-mcp-server",
      kind="py", copies=[("nickclyde-duckduckgo-mcp-server/src/duckduckgo_mcp_server", "duckduckgo_mcp_server")],
      deps=["beautifulsoup4>=4.13.3", "httpx>=0.28.1", "mcp[cli]>=2.1.1,<3", "pypdf>=6.0", "uvicorn"],
      cmd=["{PY}", "-m", "duckduckgo_mcp_server.server"],
      qual="initialize/tools-list offline; search/fetch tools call DuckDuckGo/web at tool-call time (no key), not called in smoke"),
 dict(slug="minimax-mcp", idx=16474, name="MiniMax-AI/MiniMax-MCP",
      kind="py", copies=[("MiniMax-AI-MiniMax-MCP/minimax_mcp", "minimax_mcp")],
      deps=["mcp[cli]>=2.0.0,<3", "python-dotenv", "requests", "pydantic", "httpx", "fuzzywuzzy", "python-Levenshtein", "sounddevice", "soundfile", "fastapi", "uvicorn"],
      cmd=["{PY}", "-m", "minimax_mcp.server"],
      qual="expected key-gated"),
 dict(slug="aktools-mcp", idx=16475, name="akfamily/aktools",
      kind="py", copies=[("akfamily-aktools/aktools", "aktools")],
      deps=["akshare>=1.20.65", "requests", "fastapi", "uvicorn", "python-multipart", "jinja2", "typer", "mcp>=2.3.0,<3"],
      cmd=["{PY}", "-m", "aktools.mcp_server"],
      qual="initialize/tools-list offline; get_data tool fetches AKShare financial data over network at call time (no key), not called in smoke"),
 dict(slug="ros-mcp-server", idx=16476, name="robotmcp/ros-mcp-server",
      kind="py", copies=[("robotmcp-ros-mcp-server/ros_mcp", "ros_mcp"), ("robotmcp-ros-mcp-server/config", "config"), ("robotmcp-ros-mcp-server/robot_specifications", "robot_specifications")],
      deps=["fastmcp>=2.11.3,<3", "jsonschema", "mcp[cli]>=1.13.0", "opencv-python", "pillow", "websocket-client"],
      cmd=["{PY}", "-m", "ros_mcp.main"],
      qual="initialize/tools-list offline; tools need a ROS rosbridge websocket (default 127.0.0.1:9090), not connected in smoke"),
 dict(slug="aseprite-mcp", idx=16484, name="diivi/aseprite-mcp",
      kind="py", copies=[("diivi-aseprite-mcp/aseprite_mcp", "aseprite_mcp")],
      deps=["httpx", "mcp[cli]>=1.30.0,<2", "pillow", "pydantic>=2.11,<3", "python-dotenv"],
      cmd=["{PY}", "-m", "aseprite_mcp"],
      qual="initialize/tools-list offline on host Python 3.12 (pyproject requires >=3.13); drawing tools need Aseprite binary, not called in smoke"),
 dict(slug="cnequity-mcp", idx=16486, name="rootSunc/CNEquity",
      kind="py", copies=[("rootSunc-CNEquity/src/cnequity", "cnequity")],
      deps=["equitylake-core>=0.4.1,<0.5", "click", "duckdb>=2.0", "httpx", "curl_cffi", "polars", "numpy", "pyarrow", "pypdf[crypto]", "PyYAML", "baostock", "pandas", "openpyxl", "xlrd", "fastapi", "uvicorn"],
      cmd=["{PY}", "-m", "cnequity", "mcp", "--live"], pre=[["{PY}", "-m", "cnequity", "config", "create"]],
      qual="initialize/tools-list offline; smoke uses config-create pre-step + mcp --live (no lake; empty-lake guard otherwise); tools query local lake or live source at call time; snownlp omitted (no wheel, sentiment-only dep)"),
 dict(slug="sharp-search-mcp", idx=17630, name="Belluxx/sharp-search",
      kind="py", copies=[("Belluxx-sharp-search/src/server.py", "server.py"), ("Belluxx-sharp-search/src/fetch.py", "fetch.py"), ("Belluxx-sharp-search/challenge", "challenge")],
      deps=["lxml", "curl_cffi"], cmd=["{PY}", "{BASE}/app/server.py"],
      qual="stdlib MCP server; search needs bundled SearXNG engine"),
 dict(slug="ghidra-mcp", idx=16411, name="LaurieWired/GhidraMCP",
      kind="py", copies=[("LaurieWired-GhidraMCP/src/ghidra_mcp", "ghidra_mcp")],
      deps=["mcp>=1.30,<2", "requests>=2.32,<3"],
      cmd=["{PY}", "-m", "ghidra_mcp"],
      qual="initialize/tools-list offline; tools need running Ghidra + extension bridge (or headless pyghidra + GHIDRA_INSTALL_DIR), not connected in smoke"),
 dict(slug="mcpo", idx=16429, name="open-webui/mcpo", kind="mcpo",
      copies=[("open-webui-mcpo/src/mcpo", "mcpo")],
      deps=["click", "fastapi", "mcp[cli]>=1.30.0,<2", "passlib[bcrypt]", "pydantic", "pyjwt[crypto]", "python-dotenv", "typer", "uvicorn", "watchdog"],
      cmd=[], qual="proxy"),
 dict(slug="deepwiki-mcp", idx=16481, name="regenrek/deepwiki-mcp", kind="node",
      copies=[("regenrek-deepwiki-mcp", ".")], deps=[],
      build=[["{APP}/node_modules/.bin/tsx", "--version"]],
      runner="import { runMain } from './src/index.ts';\nrunMain();\n",
      cmd=["{BASE}/app/node_modules/.bin/tsx", "{BASE}/app/run-smoke.ts"],
      qual="initialize/tools-list offline via tsx; deepwiki tool fetches DeepWiki over network at call time (no key), not called in smoke"),
 dict(slug="dembrandt-mcp", idx=16430, name="dembrandt/dembrandt", kind="node",
      copies=[("dembrandt-dembrandt", ".")], deps=[],
      build=[["{APP}/node_modules/.bin/tsc"]],
      cmd=["/usr/bin/node", "{BASE}/app/dist/mcp-server.js"],
      qual="initialize/tools-list offline; extraction tools drive a browser via playwright-core at call time, not called in smoke"),
 dict(slug="mobile-mcp", idx=16412, name="mobile-next/mobile-mcp", kind="node",
      copies=[("mobile-next-mobile-mcp", ".")], deps=[],
      build=[["{APP}/node_modules/.bin/tsc"]],
      cmd=["/usr/bin/node", "{BASE}/app/lib/index.js"],
      qual="initialize/tools-list offline; tools need Android/iOS device, emulator or cloud device, not connected in smoke"),
 dict(slug="awesome-mcp-registry", idx=16478, name="TensorBlock/awesome-mcp-servers",
      kind="node", copies=[("TensorBlock-awesome-mcp-servers/packages", "packages"),
                           ("TensorBlock-awesome-mcp-servers/data/profiles", "data/profiles"),
                           ("TensorBlock-awesome-mcp-servers/package.json", "package.json"),
                           ("TensorBlock-awesome-mcp-servers/tsconfig.base.json", "tsconfig.base.json"), ("TensorBlock-awesome-mcp-servers/README.md", "README.md"), ("TensorBlock-awesome-mcp-servers/docs", "docs")],
      deps=[], build=[["{APP}/node_modules/.bin/tsx", "packages/catalog-builder/src/cli.ts"]],
      cmd=["{BASE}/app/node_modules/.bin/tsx", "{BASE}/app/packages/registry-mcp/src/server.ts"],
      qual="registry MCP server over locally built catalog.json from downloaded profiles; initialize/tools-list offline, search tool is local-catalog only"),
 dict(slug="drawio-mcp-server", idx=16479, name="lgazo/drawio-mcp-server", kind="drawio",
      copies=[], deps=[], npm_args=["--omit=dev"], strip_dev=True, cmd=["/usr/bin/node", "{BASE}/app/build/index.js"],
      qual="initialize/tools-list offline from published drawio-mcp-server@2.6.1 npm tarball (integrity-verified, same version as downloaded tree package); diagram tools local"),
]

STATIC_FAIL = [
 dict(idx=17633, name="modelcontextprotocol/go-sdk", status="fail",
      stage="static_no_server_no_toolchain",
      error="Official Go SDK, not a standalone MCP server; no Go toolchain on host (go.mod requires go 1.26). Library for building servers."),
 dict(idx=17635, name="modelcontextprotocol/csharp-sdk", status="fail",
      stage="static_no_server_no_toolchain",
      error="Official C# SDK, not a standalone MCP server; no dotnet toolchain on host."),
 dict(idx=17628, name="tensorpass/aiconnect", status="fail",
      stage="static_remote_only",
      error="No local MCP server in tree: mcp-registry entries are remote streamable-http (tensorpass.app/mcp docs, plan.tensorpass.app/mcp account OAuth); packages are UI SDK (engines node>=26, host 24)."),
 dict(idx=16485, name="krakenfx/kraken-cli", status="fail",
      stage="static_no_toolchain_trading",
      error="Rust workspace (rust-version 1.97), no cargo toolchain on host; kraken-mcp is a trading front-end, live paths credential-gated. Not built."),
 dict(idx=16492, name="metoro-io/mcp-golang", status="fail",
      stage="static_no_server_no_toolchain",
      error="Go MCP library/SDK, not a standalone server; no Go toolchain on host."),
 dict(idx=16493, name="atlassian/atlassian-mcp-server", status="fail",
      stage="static_remote_only",
      error="Config/skills package only: mcp.json points at remote https://mcp.atlassian.com/v2/mcp (Atlassian OAuth/network). No local server code to smoke; skill text protected, not flipped."),
]

def scrub_env(base):
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(base / "home"),
           "LANG": "C.UTF-8", "TMPDIR": str(base / "tmp"),
           "PIP_DISABLE_PIP_VERSION_CHECK": "1", "PYTHONNOUSERSITE": "1",
           "PYTHONDONTWRITEBYTECODE": "1",
           "npm_config_cache": str(base / "home/.npm"),
           "npm_config_ignore_scripts": "true"}
    for k in ("HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY", "ALL_PROXY",
              "https_proxy", "http_proxy", "no_proxy", "all_proxy",
              "SSL_CERT_FILE", "SSL_CERT_DIR", "NODE_EXTRA_CA_CERTS", "NODE_USE_ENV_PROXY", "CURL_CA_BUNDLE", "REQUESTS_CA_BUNDLE", "AWS_CA_BUNDLE", "GIT_SSL_CAINFO"):
        if k in os.environ:
            env[k] = os.environ[k]
    return env

def run(cmd, cwd, env, timeout):
    try:
        p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True,
                           text=True, timeout=timeout)
        return p.returncode, (p.stdout + p.stderr)[-3000:]
    except subprocess.TimeoutExpired as e:
        return 124, ((e.stdout or b"").decode(errors="ignore") if isinstance(e.stdout, bytes) else (e.stdout or ""))[-2000:] + f"\nTIMEOUT {timeout}s"

IGNORE = shutil.ignore_patterns(".git", "node_modules", "__pycache__", ".venv", ".next")

def one(c):
    t0 = time.time()
    base = ACT / c["slug"]; app = base / "app"; venv = base / "venv"
    res = dict(idx=c["idx"], name=c["name"], slug=c["slug"], status="fail",
               stage="setup", qualification=c["qual"], smoke_output=None,
               error=None, route=None)
    try:
        (base / "home").mkdir(parents=True, exist_ok=True)
        (base / "tmp").mkdir(exist_ok=True)
        env = scrub_env(base)
        if app.exists():
            shutil.rmtree(app)
        app.mkdir(parents=True)
        for src, dst in c["copies"]:
            s = DL / src; d = app / dst
            if s.is_dir() and dst == ".":
                shutil.copytree(s, d, ignore=IGNORE, dirs_exist_ok=True)
            elif s.is_dir():
                shutil.copytree(s, d, ignore=IGNORE)
            else:
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(s, d)
        if not (venv / "bin/python").exists():
            rc, out = run([sys.executable, "-m", "venv", str(venv)], base, env, 300)
            if rc:
                res["error"] = out; return finish(res, t0)
        if c["kind"] in ("py", "mcpo"):
            if c["deps"]:
                res["stage"] = "pip_install_wheel_only"
                res["route"] = "pip install --only-binary=:all: " + " ".join(c["deps"])
                rc, out = run([str(venv / "bin/pip"), "install", "--only-binary=:all:",
                               "--no-cache-dir", "-q"] + c["deps"], base, env, 1200)
                if rc:
                    res["error"] = out; return finish(res, t0)
            rc, freeze = run([str(venv / "bin/pip"), "freeze"], base, env, 120)
            (base / "requirements.lock.txt").write_text(freeze)
        if c["kind"] == "drawio":
            res["stage"] = "npm_tarball_integrity"
            url = "https://registry.npmjs.org/drawio-mcp-server/-/drawio-mcp-server-2.6.1.tgz"
            integrity = "sha512-ozmsTSgndPefge5Y9uWScuj0Dy95gAAG/ib51wAxSFMw+cxZQ5iHoL5kT6A7kjPjUzRd6GhASZYczgUpG6TOlQ=="
            data = urllib.request.urlopen(urllib.request.Request(
                url, headers={"User-Agent": "pocket-mcp-smoke"}), timeout=300).read()
            got = base64.b64encode(hashlib.sha512(data).digest()).decode()
            assert got == integrity.removeprefix("sha512-"), "integrity mismatch"
            tgz = base / "tmp/pkg.tgz"; tgz.write_bytes(data)
            with tarfile.open(tgz) as tf:
                for m in tf.getmembers():
                    if not m.isfile() or not m.name.startswith("package/"):
                        continue
                    rel = m.name[len("package/"):]
                    if ".." in rel.split("/"):
                        continue
                    outp = app / rel; outp.parent.mkdir(parents=True, exist_ok=True)
                    f = tf.extractfile(m)
                    if f:
                        outp.write_bytes(f.read())
            res["route"] = f"npm tarball {url} integrity-verified; npm install --ignore-scripts"
            (base / "requirements.lock.txt").write_text(f"drawio-mcp-server@2.6.1\n{url}\n{integrity}\n")
        if c["kind"] in ("node", "drawio"):
            # drop prepare/preinstall scripts defensively; --ignore-scripts anyway
            pj = app / "package.json"
            if pj.exists():
                j = json.loads(pj.read_text())
                for k in ("prepare", "preinstall", "install", "postinstall"):
                    j.get("scripts", {}).pop(k, None)
                if c.get("strip_dev"):
                    j.pop("devDependencies", None)
                pj.write_text(json.dumps(j, indent=1))
            res["stage"] = "npm_install_ignore_scripts"
            if not res["route"]:
                res["route"] = "npm install --ignore-scripts (copied downloaded tree)"
            rc, out = run([shutil.which("npm") or "npm", "install", "--ignore-scripts",
                           "--no-audit", "--no-fund", "--legacy-peer-deps", "--loglevel=error"] + c.get("npm_args", []),
                          app, env, 1200)
            if rc:
                res["error"] = out; return finish(res, t0)
            if (app / "package-lock.json").exists():
                shutil.copy2(app / "package-lock.json", base / "package-lock.json")
            for b in c.get("build", []):
                res["stage"] = "build"
                cmd = [x.replace("{APP}", str(app)) for x in b]
                rc, out = run(cmd, app, env, 600)
                if rc:
                    res["error"] = f"build {cmd}: {out}"; return finish(res, t0)
            if c.get("runner"):
                (app / "run-smoke.ts").write_text(c["runner"])
            if c["slug"] == "dembrandt-mcp":
                shutil.copy2(app / "package.json", app / "dist/package.json")
        if c["kind"] == "mcpo":
            (base / "downstream.py").write_text(DOWNSTREAM)
            (base / "smoke.py").write_text(MCPO_SMOKE)
        else:
            (base / "smoke.py").write_text(SMOKE.replace(
                "__CMD__", repr(c["cmd"])).replace(
                "__PRE__", repr(c.get("pre", []))).replace(
                "__NAME__", repr(c["name"])).replace(
                "__QUAL__", repr(c["qual"])))
        res["stage"] = "smoke_sandboxed_offline"
        rc, out = run(["/opt/hatch/bin/run-sandboxed", "--input", str(base),
                       "--", str(venv / "bin/python"), "-B", str(base / "smoke.py")],
                      base, env, 300)
        res["smoke_output"] = out.strip()[-1800:]
        if rc == 0 and "PASS" in out:
            res["status"] = "pass"; res["stage"] = "done"
            m = re.search(r"QUALIFICATION:\s*(.+)", out)
            if m:
                res["qualification"] = m.group(1).strip()
        else:
            res["error"] = out
    except Exception as e:
        res["error"] = repr(e)
    return finish(res, t0)

def finish(res, t0):
    res["seconds"] = round(time.time() - t0, 1)
    print(res["status"].upper(), res["name"], res["stage"],
          (res.get("smoke_output") or res.get("error") or "")[:220].replace("\n", " | "),
          flush=True)
    return res

def main():
    only = sys.argv[1:] or None
    jobs = [c for c in CANDS if not only or c["slug"] in only]
    results = []
    with ThreadPoolExecutor(max_workers=2) as ex:
        futs = {ex.submit(one, c): c for c in jobs}
        for f in as_completed(futs):
            results.append(f.result())
    if not only:
        results += [dict(r, slug=None, qualification=r["error"],
                         smoke_output=None, route="static inspection only",
                         seconds=0) for r in STATIC_FAIL]
    results.sort(key=lambda r: r["idx"])
    out = ROOT / "ultra/mcp-smoke-wave5-results.json"
    if only and out.exists():
        old = {r["idx"]: r for r in json.loads(out.read_text())["results"]}
        for r in results:
            old[r["idx"]] = r
        results = sorted(old.values(), key=lambda r: r["idx"])
    out.write_text(json.dumps(
        {"lane": "mcp-smoke-wave4+5", "date": "2026-12-31",
         "approval": "Da 'Keep going' 2026-12-31 00:01 CT on exact sandboxed offline initialize/tools-list question",
         "pass": sum(r["status"] == "pass" for r in results),
         "fail": sum(r["status"] != "pass" for r in results),
         "results": results}, indent=1))
    print("PASS", sum(r["status"] == "pass" for r in results),
          "FAIL", sum(r["status"] != "pass" for r in results), "->", out)

if __name__ == "__main__":
    main()
