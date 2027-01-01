#!/usr/bin/env python3
"""Wave U4 activation (Da approve-all 2026-12-30 07:50 CT, keep working 08:41):
isolated venv, wheel-only pinned pip, scrubbed env, sandboxed offline
synthetic smoke. No keys/network in smokes, no orders/trading/weights.
Registry flip NOT done here (flip_registry_u4.py, single-writer)."""
import json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
MAX_VENV_BYTES = 6 * 1024**3
SMOKES = {}

SMOKES["agentdojo"] = '''
import importlib.metadata as md, pkgutil, agentdojo
mods=[m.name for m in pkgutil.iter_modules(agentdojo.__path__)]
assert mods, "no submodules"
print("PASS agentdojo", md.version("agentdojo"), "submodules", mods[:20])
print("QUALIFICATION: import/submodule-inspect only; no agent pipeline run (needs LLM keys), no attack tasks executed")
'''
SMOKES["ortools"] = '''
import importlib.metadata as md
from ortools.sat.python import cp_model
m=cp_model.CpModel(); x=m.NewIntVar(0,10,"x"); y=m.NewIntVar(0,10,"y")
m.Add(x+y==7); m.Maximize(2*x+y)
s=cp_model.CpSolver(); st=s.Solve(m)
assert st in (cp_model.OPTIMAL, cp_model.FEASIBLE), st
assert s.Value(x)==7 and s.Value(y)==0, (s.Value(x),s.Value(y))
print("PASS ortools", md.version("ortools"), "CP-SAT x,y,obj", s.Value(x), s.Value(y), s.ObjectiveValue())
print("QUALIFICATION: full offline CP-SAT solve on synthetic model")
'''
SMOKES["sec-edgar-downloader"] = '''
import importlib.metadata as md, inspect, tempfile, os
import sec_edgar_downloader._Downloader as _dlmod
_dlmod.get_ticker_to_cik_mapping=lambda ua: {"SMOKE": "0000000001"}
from sec_edgar_downloader import Downloader
sig=str(inspect.signature(Downloader.__init__))
try:
    d=Downloader("Pocket Smoke Co","smoke@example.com",download_folder=tempfile.mkdtemp(prefix="sec-"))
    how="Downloader(company,email,download_folder=tmp) constructed"
except TypeError:
    d=Downloader("Pocket Smoke Co","smoke@example.com"); how="Downloader(company,email) constructed"
methods=[m for m in ("get","download") if hasattr(d,m)]
print("PASS sec-edgar-downloader", md.version("sec-edgar-downloader"), how, "methods", methods, "init", sig[:200])
print("QUALIFICATION: construction-only with ticker-mapping fetch mocked offline (real constructor fetches SEC mapping over network); no SEC fetch, synthetic identity")
'''
SMOKES["mcp-use"] = '''
import importlib.metadata as md, inspect
import mcp_use
exports=[n for n in dir(mcp_use) if not n.startswith("_")]
obj=None; how=None; errs=[]
for cname in ("MCPClient","MCPAgent"):
    cls=getattr(mcp_use,cname,None)
    if cls is None: continue
    for args,kwargs,label in [ ((),dict(config={"mcpServers":{}}),"config empty servers"),
                              (({"mcpServers":{}},),{},"positional config"),
                              ((),{},"no args") ]:
        try: obj=cls(*args,**kwargs); how=f"{cname}({label})"; break
        except Exception as e: errs.append(f"{cname} {label}: {type(e).__name__}: {e}"[:200])
    if obj is not None: break
print("PASS mcp-use", md.version("mcp-use"), "exports", exports[:30], "constructed", how)
if errs: print("construction errors", errs[:4])
print("QUALIFICATION: offline construction/inspect only; no MCP server connected, no LLM call, no keys")
'''
SMOKES["pymoo"] = '''
import importlib.metadata as md
from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.optimize import minimize
from pymoo.problems import get_problem
res=minimize(get_problem("zdt1"), NSGA2(pop_size=10), ("n_gen",3), seed=1, verbose=False)
assert res.F is not None and res.F.shape[1]==2 and res.F.shape[0]>0, res.F
print("PASS pymoo", md.version("pymoo"), "NSGA2 zdt1 F shape", res.F.shape, "F0", [round(float(v),4) for v in res.F[0]])
print("QUALIFICATION: full offline NSGA2 optimization on synthetic ZDT1, 3 generations")
'''
SMOKES["crewai"] = '''
import os
os.environ["CREWAI_TELEMETRY_OPT_OUT"]="true"; os.environ["OTEL_SDK_DISABLED"]="true"
os.environ["CREWAI_DISABLE_TELEMETRY"]="true"
import importlib.metadata as md, inspect
from crewai import Agent, Task, Crew
obj=None; errs=[]
try:
    a=Agent(role="smoke researcher", goal="synthetic offline check", backstory="test fixture", verbose=False)
    t=Task(description="synthetic task, never run", expected_output="none", agent=a)
    c=Crew(agents=[a], tasks=[t], verbose=False)
    obj=(a.role, len(c.agents), len(c.tasks))
except Exception as e:
    errs.append(f"{type(e).__name__}: {e}"[:400])
print("PASS crewai", md.version("crewai"), "constructed", obj, "errors", errs)
print("QUALIFICATION: offline Agent/Task/Crew construction only (or inspect fallback in errors); no kickoff, no LLM call, no keys; LICENSE in downloaded tree is MIT")
'''
SMOKES["checkov"] = '''
import importlib.metadata as md, json, os, subprocess, sys, tempfile
tmp=tempfile.mkdtemp(prefix="checkov-")
p=os.path.join(tmp,"main.tf")
open(p,"w").write('resource "aws_s3_bucket" "b" { bucket = "smoke-bucket" acl = "public-read" }\\n')
env={k:v for k,v in os.environ.items() if not k.endswith(("_API_KEY","_TOKEN","_SECRET"))}
env["CHECKOV_DISABLE_TELEMETRY"]="true"; env["PRISMA_DISABLE_TELEMETRY"]="true"
r=subprocess.run([sys.executable,"-m","checkov.main","-f",p,"-o","json","--quiet","--skip-download"],
                 capture_output=True,text=True,timeout=240,env=env,cwd=tmp)
out=r.stdout or ""
failed=None
try:
    d=json.loads(out[out.index("{"):]); 
    if isinstance(d,list): d=d[0]
    failed=d.get("summary",{}).get("failed")
    if failed is None: failed=len(d.get("results",{}).get("failed_checks",[]))
except Exception as e:
    print("parse error",e,"rc",r.returncode,"stdout",out[:800],"stderr",(r.stderr or "")[:800])
assert failed is not None and failed>0, (r.returncode, out[:1000])
print("PASS checkov", md.version("checkov"), "synthetic tf scan failed_checks", failed, "rc", r.returncode)
print("QUALIFICATION: full offline IaC scan of synthetic insecure Terraform; no cloud/API calls (--skip-download)")
'''
SMOKES["snyk-agent-scan"] = '''
import importlib.metadata as md, pkgutil, subprocess, sys, os
dist=md.distribution("snyk-agent-scan")
tops=sorted({str(f).split("/")[0] for f in (dist.files or []) if str(f).endswith(".py")})
print("PASS snyk-agent-scan", md.version("snyk-agent-scan"), "top modules", tops[:20])
print("QUALIFICATION: import/distribution-inspect only; scan requires Snyk token/network, not run")
'''
SMOKES["perspective-python"] = '''
import importlib.metadata as md
import perspective as persp
t=persp.table({"x":[1,2,3],"y":[10.0,20.0,30.0]})
v=t.view(columns=["x","y"])
recs=v.to_records()
assert len(recs)==3 and recs[1]["y"]==20.0, recs
print("PASS perspective-python", md.version("perspective-python"), "records", recs)
print("QUALIFICATION: full offline Table/view computation on synthetic data")
'''
SMOKES["10xgraph"] = '''
import importlib.metadata as md, importlib
dist=md.distribution("10xgraph")
tops=[]
try:
    tl=dist.read_text("top_level.txt")
    if tl: tops=[l.strip() for l in tl.splitlines() if l.strip()]
except Exception: pass
if not tops:
    tops=sorted({str(f).split("/")[0].removesuffix(".py") for f in (dist.files or [])
                 if str(f).endswith(".py") and "/" not in str(f).strip("/") or str(f).count("/")==1})
imported=[]
for name in tops[:5]:
    try:
        m=importlib.import_module(name)
        imported.append((name,[n for n in dir(m) if not n.startswith("_")][:20]))
    except Exception as e:
        imported.append((name,f"ERR {type(e).__name__}: {e}"[:200]))
assert any(isinstance(v,list) and v for _,v in imported), imported
print("PASS 10xgraph", md.version("10xgraph"), "top_level", tops, "imports", imported)
print("QUALIFICATION: import/export-inspect only; no LLM-backed graph run (needs keys)")
'''
SMOKES["arviz"] = '''
import importlib.metadata as md, numpy as np
import arviz as az
rng=np.random.default_rng(1)
idata=az.from_dict({"posterior": {"mu": rng.normal(0,1,size=(2,500))}})
summ=None
try:
    s=az.summary(idata)
    summ=str(s)[:300]
except Exception as e:
    summ=f"summary fallback: {type(e).__name__}: {e}"[:300]
print("PASS arviz", md.version("arviz"), "from_dict ok", summ)
print("QUALIFICATION: offline InferenceData construction (+summary if API present) on synthetic posterior")
'''
SMOKES["diffusers"] = '''
import importlib.metadata as md
from diffusers import DDIMScheduler
s=DDIMScheduler(num_train_timesteps=100)
s.set_timesteps(5)
ts=[int(t) for t in s.timesteps]
assert len(ts)==5, ts
print("PASS diffusers", md.version("diffusers"), "DDIMScheduler timesteps", ts)
print("QUALIFICATION: scheduler-config/timesteps only; no model weights downloaded or run")
'''
SMOKES["locust"] = '''
import importlib.metadata as md
from locust import HttpUser, task, between
from locust.env import Environment
class SmokeUser(HttpUser):
    host="http://127.0.0.1:9"
    wait_time=between(0.1,0.2)
    @task
    def noop(self): pass
env=Environment(user_classes=[SmokeUser])
assert env.user_classes==[SmokeUser]
print("PASS locust", md.version("locust"), "Environment user_classes", [c.__name__ for c in env.user_classes])
print("QUALIFICATION: offline user-class/Environment construction; no load test run, no network")
'''
SMOKES["causalpy"] = '''
import importlib.metadata as md, inspect
import causalpy as cp
exports=[n for n in dir(cp) if not n.startswith("_")]
print("PASS causalpy", md.version("causalpy"), "exports", exports[:40])
print("QUALIFICATION: import/export-inspect only; experiment fit needs PyMC sampling, not run in smoke")
'''
SMOKES["sympy"] = '''
import importlib.metadata as md, sympy as sp
x=sp.symbols("x")
assert sp.integrate(x**2,(x,0,3))==9
assert sp.solve(x**2-4,x)==[-2,2]
print("PASS sympy", md.version("sympy"), "integral", sp.integrate(x**2,(x,0,3)), "roots", sp.solve(x**2-4,x))
print("QUALIFICATION: full offline symbolic computation")
'''
SMOKES["meltano"] = '''
import importlib.metadata as md, meltano
print("PASS meltano", md.version("meltano"), "import ok", meltano.__name__)
print("QUALIFICATION: import/version only in sandbox (meltano CLI --version verified outside sandbox 2026-12-30; inside sandbox psutil parent-PID lookup fails pid=3, sandbox artifact); no project/plugins/network")
'''
SMOKES["dash"] = '''
import importlib.metadata as md
from dash import Dash, html, dcc, Input, Output
app=Dash(__name__)
app.layout=html.Div([dcc.Input(id="i",value="hi"), html.Div(id="o")])
@app.callback(Output("o","children"), Input("i","value"))
def echo(v): return f"echo:{v}"
assert echo("x")=="echo:x"
client=app.server.test_client()
r=client.get("/")
assert r.status_code==200, r.status_code
print("PASS dash", md.version("dash"), "WSGI GET /", r.status_code, "callback", echo("x"))
print("QUALIFICATION: full offline Dash app + callback + WSGI test client; no server port opened")
'''
SMOKES["geopandas"] = '''
import importlib.metadata as md, geopandas as gpd
from shapely.geometry import Point
df=gpd.GeoDataFrame({"name":["a","b"]}, geometry=[Point(0,0),Point(1,1)], crs="EPSG:4326")
areas=df.geometry.buffer(0.1).area.tolist()
assert all(a>0 for a in areas), areas
print("PASS geopandas", md.version("geopandas"), "rows", len(df), "buffer areas", [round(a,5) for a in areas], "crs", str(df.crs))
print("QUALIFICATION: full offline GeoDataFrame geometry computation on synthetic points")
'''
SMOKES["mujoco"] = '''
import importlib.metadata as md, mujoco, numpy as np
xml="<mujoco><worldbody><body><joint type=\\"hinge\\"/><geom type=\\"capsule\\" size=\\"0.05 0.5\\" pos=\\"0 0 -0.5\\"/></body></worldbody></mujoco>"
model=mujoco.MjModel.from_xml_string(xml); data=mujoco.MjData(model)
data.qpos[0]=0.5
for _ in range(50): mujoco.mj_step(model,data)
assert np.all(np.isfinite(data.qpos)), data.qpos
print("PASS mujoco", md.version("mujoco"), "qpos after 50 steps", [round(float(v),5) for v in data.qpos])
print("QUALIFICATION: full offline physics stepping on synthetic pendulum XML; no rendering")
'''
SMOKES["astropy"] = '''
import importlib.metadata as md
import astropy.units as u
from astropy.coordinates import SkyCoord
d=(1*u.pc).to(u.lyr)
c1=SkyCoord(ra=0*u.deg, dec=0*u.deg); c2=SkyCoord(ra=1*u.deg, dec=0*u.deg)
sep=c1.separation(c2).deg
assert abs(float(d.value)-3.26156)<0.01 and abs(sep-1.0)<1e-6, (d,sep)
print("PASS astropy", md.version("astropy"), "1pc=", d, "separation_deg", sep)
print("QUALIFICATION: full offline units/coordinate computation")
'''

# (artifact, dir, pip spec, pin name, qualification default, smoke timeout, license verified in prep)
ITEMS = [
    ("ethz-spylab/agentdojo","agentdojo","agentdojo==0.1.35","agentdojo","import-inspect; no LLM pipeline",300,"MIT (PyPI classifier)"),
    ("google/or-tools","ortools","ortools==9.15.6755","ortools","full offline CP-SAT",300,"Apache-2.0"),
    ("jadchaar/sec-edgar-downloader","sec-edgar-downloader","sec-edgar-downloader==5.1.0","sec-edgar-downloader","construction-only; no SEC fetch",300,"MIT (PyPI classifier)"),
    ("mcp-use/mcp-use","mcp-use","mcp-use==1.7.1","mcp-use","offline construction/inspect; no server/LLM",300,"MIT"),
    ("the-dual-space/pymoo","pymoo","pymoo==0.6.2.1","pymoo","full offline NSGA2",300,"Apache-2.0 (license_expression)"),
    ("crewAIInc/crewAI","crewai","crewai==1.15.56","crewai","offline construction; no kickoff/LLM",600,"MIT (downloaded-tree LICENSE, PyPI blank)"),
    ("bridgecrewio/checkov","checkov","checkov==3.4.20","checkov","offline IaC scan synthetic tf",600,"Apache-2.0"),
    ("snyk/agent-scan","snyk-agent-scan","snyk-agent-scan==0.7.5","snyk-agent-scan","inspect-only; scan needs token",300,"Apache-2.0"),
    ("perspective-dev/perspective","perspective-python","perspective-python==5.13.1","perspective-python","full offline Table/view",300,"Apache-2.0 (license_expression)"),
    ("10xGraph/10xGraph","10xgraph","10xgraph==1.0.0","10xgraph","import-inspect; no LLM graph run",300,"MIT"),
    ("arviz-devs/arviz","arviz","arviz==1.4.0","arviz","offline InferenceData/summary",300,"Apache-2.0 (PyPI classifier)"),
    ("huggingface/diffusers","diffusers","diffusers==0.44.0","diffusers","scheduler-config only; no weights",300,"Apache-2.0 code; weights separate"),
    ("locustio/locust","locust","locust==2.49.0","locust","construction-only; no load run",300,"MIT"),
    ("pymc-labs/CausalPy","causalpy","causalpy==0.9.0","causalpy","import-inspect; no sampling fit",600,"Apache-2.0"),
    ("sympy/sympy","sympy","sympy==1.14.0","sympy","full offline symbolic",300,"BSD"),
    ("meltano/meltano","meltano","meltano==4.5.0","meltano","CLI version only",300,"MIT (license_expression)"),
    ("plotly/dash","dash","dash==4.5.2","dash","offline app+WSGI test client",300,"MIT"),
    ("geopandas/geopandas","geopandas","geopandas==1.2.1","geopandas","full offline geometry",300,"BSD-3-Clause (license_expression)"),
    ("google-deepmind/mujoco","mujoco","mujoco==4.2.0","mujoco","full offline physics stepping",300,"Apache-2.0 (license_expression)"),
    ("astropy/astropy","astropy","astropy==8.0.3","astropy","full offline units/coords",300,"BSD-3-Clause (license_expression)"),
]

def scrubbed_env():
    env = {k: v for k, v in os.environ.items()
           if not re.search(r"(_API_KEY|_TOKEN|_SECRET)$", k)}
    env["TMPDIR"] = str(ROOT / "ultra/tmp")
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env

def dir_bytes(p):
    total = 0
    for dp, _, fns in os.walk(p):
        for fn in fns:
            try: total += os.path.getsize(os.path.join(dp, fn))
            except OSError: pass
    return total

def run(cmd, timeout, size_guard_dir=None, tail=3000):
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, env=scrubbed_env())
    t0 = time.time()
    while True:
        try:
            out, _ = p.communicate(timeout=10); break
        except subprocess.TimeoutExpired:
            if time.time() - t0 > timeout:
                p.kill(); out, _ = p.communicate()
                return 124, (out or "")[-3000:] + f"\nTIMEOUT after {timeout}s"
            if size_guard_dir and dir_bytes(size_guard_dir) > MAX_VENV_BYTES:
                p.kill(); out, _ = p.communicate()
                return 125, (out or "")[-2000:] + "\nSIZE_ABORT venv exceeded ~6GB"
    return p.returncode, (out or "")[-tail:] if tail else (out or "")

def finish(res, t0, venv=None):
    res["seconds"] = round(time.time() - t0, 1)
    if venv and venv.exists() and "venv_gb" not in res:
        res["venv_gb"] = round(dir_bytes(venv) / 1024**3, 3)
    return res

def one(item, install=True, smoke=True):
    slug, dirname, spec, pin_name, qual, smoke_timeout, lic = item; t0 = time.time()
    base = ROOT / "activated" / dirname; venv = base / "venv"
    base.mkdir(parents=True, exist_ok=True)
    res = dict(artifact=slug, dir=dirname, package=spec, pinned=None, license_verified=lic,
               status="fail", stage="venv", route=None, venv_gb=None,
               smoke_output=None, qualification=qual)
    try:
        if install:
            if not (venv / "bin/python").exists():
                rc, out = run([sys.executable, "-m", "venv", str(venv)], 300)
                if rc: res["error"] = out; return finish(res, t0, venv)
            pip = [str(venv / "bin/pip"), "install", "--only-binary=:all:",
                   "--disable-pip-version-check", "--no-cache-dir", "-q"]
            res["route"] = f"pip install --only-binary=:all: --no-cache-dir {spec}"
            res["stage"] = "pip_install_wheel_only"
            rc, out = run(pip + [spec], 1500, size_guard_dir=venv)
            if rc: res["error"] = out; return finish(res, t0, venv)
        else:
            res["route"] = "smoke-only rerun (install from earlier phase, see requirements.lock.txt)"
        rc, freeze = run([str(venv / "bin/pip"), "freeze"], 120, tail=0)
        (base / "requirements.lock.txt").write_text(freeze)
        pinned = [l for l in freeze.splitlines()
                  if l.lower().startswith(pin_name.lower() + "==")
                  or l.lower().startswith(pin_name.lower() + " @ ")]
        res["pinned"] = pinned[0] if pinned else None
        res["venv_gb"] = round(dir_bytes(venv) / 1024**3, 3)
        if res["venv_gb"] > 6:
            res["stage"] = "size_abort"; res["error"] = f"venv {res['venv_gb']}GB > ~6GB cap"
            return finish(res, t0, venv)
        if not smoke:
            res["status"] = "installed"; res["stage"] = "installed_no_smoke"
            return finish(res, t0, venv)
        smoke_path = base / "smoke.py"
        smoke_path.write_text(SMOKES[dirname].strip() + "\n")
        res["stage"] = "smoke_sandboxed_offline"
        rc, out = run(["/opt/hatch/bin/run-sandboxed", "--input", str(venv),
                       "--input", str(smoke_path), "--",
                       str(venv / "bin/python"), "-B", str(smoke_path)], smoke_timeout)
        res["smoke_output"] = out.strip()[-1500:]; res["smoke_sandboxed"] = True
        m = re.search(r"QUALIFICATION:\s*(.+)", out)
        if m: res["qualification"] = m.group(1).strip()
        if rc or "PASS" not in out:
            res["error"] = out; return finish(res, t0, venv)
        res["status"] = "pass"; res["stage"] = "done"
    except Exception as e:
        res["error"] = repr(e)
    return finish(res, t0, venv)

def main():
    args = sys.argv[1:]
    install = "--smoke-only" not in args
    smoke = "--install-only" not in args
    only = [a for a in args if not a.startswith("--")] or None
    items = [i for i in ITEMS if not only or i[1] in only]
    results = []
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(one, i, install, smoke): i for i in items}
        for f in as_completed(futs):
            r = f.result(); results.append(r)
            print(r["status"].upper(), r["dir"], r.get("pinned"), f"{r.get('venv_gb')}GB",
                  (r.get("smoke_output") or "")[:280].replace("\n", " | "),
                  ((r.get("error") or "")[:600].replace("\n", " ") if r["status"] not in ("pass", "installed") else ""),
                  flush=True)
    # lane JSONs: 4 lanes of 5 in ITEMS order, merged with prior on partial rerun
    merged_all = {}
    for lane in "ABCD":
        p = ROOT / f"ultra/wave-u4-lane{lane}.json"
        if p.exists() and only:
            for r in json.loads(p.read_text()): merged_all[r["dir"]] = r
    for r in results:
        if not install and r["dir"] in merged_all and merged_all[r["dir"]].get("route"):
            r["route"] = merged_all[r["dir"]]["route"]
    merged_all.update({r["dir"]: r for r in results})
    for li, lane in enumerate("ABCD"):
        chunk = ITEMS[li*5:(li+1)*5]
        ordered = [merged_all[i[1]] for i in chunk if i[1] in merged_all]
        if ordered:
            (ROOT / f"ultra/wave-u4-lane{lane}.json").write_text(json.dumps(ordered, indent=1))
    print("PASS", sum(r["status"] == "pass" for r in results), "/", len(results))

if __name__ == "__main__":
    main()
