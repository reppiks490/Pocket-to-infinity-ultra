#!/usr/bin/env python3
"""MCP smoke wave8 (Da approved 2026-12-31 04:01 CT explicitly:
download next quarantined batch + solo-retry, sandboxed offline MCP
smokes on wave7 downloads flipping PASS-only).
46 smoke_queue from ultra/mcp-wave8-vet.json smallest-first.
Isolated venv on home disk / node --ignore-scripts, wheel-only pip,
scrubbed env no API keys, smoke in run-sandboxed (no network), no real
service calls. Downloaded trees copied (never run in place) to
activated/<slug>/app. PASS = initialize + tools/list (>=1 tool) offline
in sandbox. Trading servers and oversize/no-root-entry monorepos are
static FAIL (not built/flipped). Registry flip is separate single-writer.
"""
import json, os, re, shutil, subprocess, sys, time, tomllib
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
ACT = ROOT / "activated"
VET = json.load(open(ROOT / "ultra/mcp-wave8-vet.json"))
QUEUE = [i for i in VET["items"] if i["static_verdict"] == "smoke_queue"]
OUT = ROOT / "ultra/mcp-smoke-wave8-results.json"
QUAL = ("initialize/tools-list offline in sandbox, scrubbed env, no keys; "
        "tool calls not exercised and may need a service/key/local app at call time")

SMOKE = open(ROOT / "ultra/mcp_smoke_wave5.py").read().split("SMOKE = '''",1)[1].split("'''",1)[0]
SMOKE = SMOKE.replace("\\\\n", "\\n")  # raw-source extraction double-escapes
# sequential handshake: some SDKs drop tools/list sent before initialize completes
SMOKE = SMOKE.replace(
    "    for m in msgs:\n        p.stdin.write(json.dumps(m) + \"\\n\"); p.stdin.flush()\n    t.join(timeout=45)",
    "    import time as _t\n"
    "    try: p.stdin.write(json.dumps(msgs[0]) + \"\\n\"); p.stdin.flush()\n    except Exception: pass\n"
    "    _end=_t.time()+25\n"
    "    while 1 not in out and _t.time()<_end and p.poll() is None: _t.sleep(0.2)\n"
    "    try:\n        for m in msgs[1:]:\n            p.stdin.write(json.dumps(m) + \"\\n\"); p.stdin.flush()\n    except Exception: pass\n"
    "    _end=_t.time()+25\n"
    "    while 2 not in out and _t.time()<_end and p.poll() is None: _t.sleep(0.2)")

# idx -> overrides: args, entry (relpath), py_entry (module:func), static fail reason
OVERRIDE = {
 16577: dict(static="static_trading_workspace: OKX trading kit monorepo (pnpm workspace, packages/mcp); trading front-end, not built/flipped"),
 16570: dict(static="static_trading: risk-aware trading agents MCP; trading front-end, not built/flipped"),
 16561: dict(static="static_trading_no_root_manifest: broker/trading distro monorepo, no root manifest; not built/flipped"),
 16538: dict(wrapper="obsidian"),
 17649: dict(entry="src/index.ts"),
 16559: dict(entry="src/index.js"),
 16553: dict(entry="mcp/dist/index.js"),
 16568: dict(build_cmd=["bun","build","{APP}/src/server.ts","--outdir","{APP}/dist","--target","node","--format","esm","--external","duckdb"]),
 16540: dict(build_tsc="tsconfig.build.json"),
 16567: dict(static="static_no_entry: root main index.js absent, no bin/MCP entry at root (multi-service monorepo); deferred"),
 16557: dict(dep_replace={"dbtlabs-vortex":"dbtlabs-vortex==0.2.1"}),
 16551: dict(entry="mcp-server.js"),
 17973: dict(entry="api/index.mjs"),
}
STATIC_NO_ROOT = "static_no_root_entry: no root package.json/pyproject MCP entry (monorepo/other toolchain); deferred, not built"
STATIC_BIG = "static_deferred_oversize: tree >80MB monorepo/assets; copy+install deferred to protect disk floor, not built"

def slugify(repo):
    s = re.sub(r"[^a-z0-9]+","-",repo.lower()).strip("-")
    if (ACT/s).exists() and not (ACT/s/"wave8.json").exists():
        s += "-w8"
    return s

def scrub_env(base):
    env = {"PATH":"/usr/local/bin:/usr/bin:/bin","HOME":str(base/"home"),
           "LANG":"C.UTF-8","TMPDIR":str(base/"tmp"),
           "PIP_DISABLE_PIP_VERSION_CHECK":"1","PYTHONNOUSERSITE":"1",
           "PYTHONDONTWRITEBYTECODE":"1","npm_config_cache":str(base/"home/.npm"),
           "npm_config_ignore_scripts":"true","CI":"1"}
    for k in ("HTTPS_PROXY","HTTP_PROXY","NO_PROXY","ALL_PROXY","https_proxy",
              "http_proxy","no_proxy","all_proxy","SSL_CERT_FILE","SSL_CERT_DIR",
              "NODE_EXTRA_CA_CERTS","NODE_USE_ENV_PROXY","CURL_CA_BUNDLE",
              "REQUESTS_CA_BUNDLE","AWS_CA_BUNDLE","GIT_SSL_CAINFO"):
        if k in os.environ: env[k]=os.environ[k]
    return env

def run(cmd,cwd,env,timeout):
    try:
        p=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,text=True,timeout=timeout)
        return p.returncode,(p.stdout+p.stderr)[-3000:]
    except subprocess.TimeoutExpired as e:
        out=e.stdout.decode(errors="ignore") if isinstance(e.stdout,bytes) else (e.stdout or "")
        return 124,out[-2000:]+f"\nTIMEOUT {timeout}s"

IGNORE=shutil.ignore_patterns(".git","node_modules","__pycache__",".venv",".next",".turbo")

def classify(item):
    p=Path(item["path"]); ov=OVERRIDE.get(item["idx"],{})
    if "static" in ov: return "static",ov["static"]
    pj,pp=p/"package.json",p/"pyproject.toml"
    pkg=None
    if pj.exists():
        try: pkg=json.loads(pj.read_text(errors="ignore"))
        except Exception: pkg=None
    py=None
    if pp.exists():
        try: py=tomllib.loads(pp.read_text(errors="ignore"))
        except Exception: py=None
    scripts=(py or {}).get("project",{}).get("scripts",{}) if py else {}
    py_deps=(py or {}).get("project",{}).get("dependencies",[]) if py else []
    py_mcp=any(re.match(r"(?i)(mcp|fastmcp)\b",d) for d in py_deps)
    if item["bytes"]>80_000_000: return "static",STATIC_BIG
    # python when pyproject has mcp deps + script and (no pkg bin or lang python w/o pkg)
    if py and py_mcp and scripts and (not pkg or not pkg.get("bin")):
        return "py",dict(py=py,scripts=scripts,deps=py_deps)
    if pkg and (pkg.get("bin") or pkg.get("main")):
        b=pkg.get("bin")
        if isinstance(b,dict): b=next(iter(b.values()),None)
        if b and str(b).endswith((".sh",)): return "static","static_no_server_entry: root bin is install shell script, no MCP server entry"
        return "node",dict(pkg=pkg,bin=ov.get("entry") or b or pkg.get("main"))
    if py and scripts:
        return "py",dict(py=py,scripts=scripts,deps=py_deps)
    if pkg and pkg.get("workspaces"):
        return "static","static_workspace_monorepo: root workspace with no root MCP bin; subpackage build deferred"
    return "static",STATIC_NO_ROOT

def finish(res,t0):
    res["seconds"]=round(time.time()-t0,1)
    print(res["status"].upper(),res["name"],res["stage"],
          (res.get("smoke_output") or res.get("error") or "")[:200].replace("\n"," | "),flush=True)
    return res

def one(item):
    t0=time.time(); ov=OVERRIDE.get(item["idx"],{})
    slug=slugify(item["repo"])
    res=dict(idx=item["idx"],name=item["repo"],slug=slug,status="fail",stage="setup",
             qualification=QUAL,smoke_output=None,error=None,route=None,bytes=item["bytes"])
    kind,info=classify(item)
    res["kind"]=kind
    if kind=="static":
        res.update(stage=info.split(":")[0],error=info,qualification=info,route="static inspection only",slug=None)
        return finish(res,t0)
    base=ACT/slug; app=base/"app"; venv=base/"venv"
    try:
        if shutil.disk_usage(ROOT).free < 40*1024**3:
            res.update(stage="disk_floor",error="disk below 40GiB floor; deferred"); return finish(res,t0)
        (base/"home").mkdir(parents=True,exist_ok=True); (base/"tmp").mkdir(exist_ok=True)
        (base/"wave8.json").write_text(json.dumps(dict(idx=item["idx"],repo=item["repo"])))
        env=scrub_env(base)
        if app.exists(): shutil.rmtree(app)
        shutil.copytree(item["path"],app,ignore=IGNORE)
        for d in ov.get("pre_mkdir",[]): (app/d).mkdir(parents=True,exist_ok=True)
        if not (venv/"bin/python").exists():
            rc,out=run([sys.executable,"-m","venv",str(venv)],base,env,300)
            if rc: res["error"]=out; return finish(res,t0)
        cmd=None
        if kind=="py":
            deps=[]
            for d in info["deps"]:
                d=d.split(";")[0].strip()
                if not d or "://" in d or d.startswith((".","/")) or " @ " in d: continue
                deps.append(ov.get("dep_replace",{}).get(d.split("~")[0].split(">")[0].split("=")[0].split("<")[0].strip(),d))
            # cap pathological dep sets
            if len(deps)>45:
                res.update(stage="static_dep_cap",error=f"{len(deps)} direct deps; deferred heavy install",qualification="deferred heavy python deps")
                return finish(res,t0)
            if deps:
                res["stage"]="pip_install_wheel_only"
                res["route"]="pip install --only-binary=:all: "+" ".join(deps)
                rc,out=run([str(venv/"bin/pip"),"install","--only-binary=:all:","--no-cache-dir","-q"]+deps,base,env,900)
                if rc: res["error"]=out; return finish(res,t0)
            rc,freeze=run([str(venv/"bin/pip"),"freeze"],base,env,120)
            (base/"requirements.lock.txt").write_text(freeze)
            scripts=info["scripts"]
            pick=None
            for k,v in scripts.items():
                if "mcp" in k.lower(): pick=v; break
            pick=pick or next(iter(scripts.values()),None)
            if not pick:
                res.update(stage="static_no_entry",error="no project.scripts entry"); return finish(res,t0)
            mod,func=pick.split(":")[0],pick.split(":")[1].split("[")[0] if ":" in pick else "main"
            cmd=["{PY}","-c",f"import sys; sys.path.insert(0,'{{BASE}}/app/src'); sys.path.insert(0,'{{BASE}}/app'); from {mod} import {func}; {func}()"]
            # also src layout via PYTHONPATH in smoke is app only; -c inserts src
        else: # node
            pj=app/"package.json"; j=json.loads(pj.read_text())
            for k in ("prepare","preinstall","install","postinstall"):
                j.get("scripts",{}).pop(k,None)
            pj.write_text(json.dumps(j,indent=1))
            res["stage"]="npm_install_ignore_scripts"
            res["route"]="npm install --ignore-scripts (copied downloaded tree)"
            rc,out=run([shutil.which("npm") or "npm","install","--ignore-scripts","--no-audit",
                        "--no-fund","--legacy-peer-deps","--loglevel=error"],app,env,900)
            if rc: res["error"]=out; return finish(res,t0)
            if (app/"package-lock.json").exists():
                shutil.copy2(app/"package-lock.json",base/"package-lock.json")
            (base/"requirements.lock.txt").write_text("npm install --ignore-scripts; see package-lock.json\n")
            entry=info["bin"]
            entry_path=app/entry if entry else None
            if entry and not entry_path.exists():
                # build with local tsc/tsup/esbuild if present (no npm build script)
                res["stage"]="build"
                built=False
                if ov.get("build_cmd"):
                    bun=shutil.which("bun") or "/opt/hatch-image/bin/bun"
                    bc=[bun if c=="bun" else c.replace("{APP}",str(app)).replace("{BASE}",str(base)) for c in ov["build_cmd"]]
                    rc,out=run(["/opt/hatch/bin/run-sandboxed","--input",str(app),"--output",str(app/"dist")+"/","--"]+bc,app,env,600)
                    res["build_output"]=out[-800:]
                for tool,args in (("tsc",["-p",ov["build_tsc"]] if ov.get("build_tsc") else []),
                                  ("tsup",[]),("esbuild",[])):
                    tb=app/"node_modules/.bin"/tool
                    if tb.exists() and tool=="tsc":
                        rc,out=run([str(tb)]+args,app,env,600)
                        res["build_output"]=(res.get("build_output") or "")+out[-800:]
                        if entry_path.exists(): built=True; break
                if not entry_path.exists() and (app/"node_modules/.bin/tsup").exists():
                    rc,out=run(["/opt/hatch/bin/run-sandboxed","--output",str(base)+"/","--",
                                str(app/"node_modules/.bin/tsup")],app,env,600)
                    res["build_output"]=(res.get("build_output") or "")+out[-500:]
                if not entry_path.exists():
                    # tsx direct on TS entry candidate
                    tsx=app/"node_modules/.bin/tsx"
                    cand=[c for c in item["entry_candidates"] if c.endswith(".ts") and (app/c).exists()]
                    if tsx.exists() and cand:
                        cmd=["{BASE}/app/node_modules/.bin/tsx",f"{{BASE}}/app/{cand[0]}"]+ov.get("args",[])
                    else:
                        res.update(error=f"entry {entry} not present after tsc build; build script not run (sandbox policy). {(res.get('build_output') or '')[-500:]}")
                        return finish(res,t0)
            if cmd is None:
                if entry.endswith(".ts"):
                    tsx=app/"node_modules/.bin/tsx"
                    runner=str(tsx) if tsx.exists() else "/usr/bin/node"
                    cmd=[runner.replace(str(app),"{BASE}/app"),f"{{BASE}}/app/{entry}"]+ov.get("args",[])
                else:
                    cmd=["/usr/bin/node",f"{{BASE}}/app/{entry}"]+ov.get("args",[])
        if ov.get("wrapper")=="obsidian":
            (app/"run-obsidian.mjs").write_text(
                "import {spawn} from 'node:child_process';import fs from 'node:fs';import os from 'node:os';import path from 'node:path';\n"
                "const vault=fs.mkdtempSync(path.join(os.tmpdir(),'pocket-vault-'));fs.mkdirSync(path.join(vault,'.obsidian'));\n"
                "const child=spawn(process.execPath,[path.join(path.dirname(new URL(import.meta.url).pathname),'dist/main.js'),'serve','--vault','notes='+vault],{stdio:'inherit'});\n"
                "child.on('exit',c=>process.exit(c??1));\n")
            cmd=["/usr/bin/node","{BASE}/app/run-obsidian.mjs"]
        (base/"smoke.py").write_text(SMOKE.replace("__CMD__",repr(cmd)).replace(
            "__PRE__",repr([])).replace("__NAME__",repr(item["repo"])).replace("__QUAL__",repr(QUAL)))
        res["stage"]="smoke_sandboxed_offline"; res["cmd"]=cmd
        rc,out=run(["/opt/hatch/bin/run-sandboxed","--input",str(base),"--",
                    str(venv/"bin/python"),"-B",str(base/"smoke.py")],base,env,300)
        res["smoke_output"]=out.strip()[-1800:]
        if rc==0 and "PASS" in out:
            res["status"]="pass"; res["stage"]="done"
        else:
            res["error"]=out
    except Exception as e:
        res["error"]=repr(e)
    return finish(res,t0)

def main():
    only=set(sys.argv[1:]) or None
    jobs=[i for i in QUEUE if not only or str(i["idx"]) in only or i["repo"] in only]
    results=[]
    if OUT.exists() and only:
        results=json.loads(OUT.read_text())["results"]
        done={r["idx"] for r in results}
        jobs=[j for j in jobs]  # rerun requested, replace below
    with ThreadPoolExecutor(max_workers=int(os.environ.get("WAVE8_WORKERS","3"))) as ex:
        futs={ex.submit(one,j):j for j in jobs}
        for f in as_completed(futs):
            r=f.result()
            results=[x for x in results if x["idx"]!=r["idx"]]+[r]
            results.sort(key=lambda x:x["bytes"])
            OUT.write_text(json.dumps(dict(lane="mcp-smoke-wave8",date="2026-12-31",
                approval="Da approved 2026-12-31 04:01 CT explicitly: sandboxed offline MCP smokes flipping PASS-only",
                queue=len(QUEUE),pass_=sum(r["status"]=="pass" for r in results),
                fail=sum(r["status"]!="pass" for r in results),results=results),indent=1))
    print("PASS",sum(r["status"]=="pass" for r in results),
          "FAIL",sum(r["status"]!="pass" for r in results),"of",len(results),"->",OUT)

if __name__=="__main__": main()
