#!/usr/bin/env python3
"""Wave U3 Lane B activation: isolated venv, wheel-only pip, pinned freeze,
sandboxed offline smoke. No keys/network/orders/trading/weights.
Registry flip is a separate step (NOT done here)."""
import json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
MAX_VENV_BYTES = 6 * 1024**3

SMOKES = {}
SMOKES["dowhy"] = '''
import importlib.metadata as md
import numpy as np, pandas as pd
from dowhy import CausalModel
rng = np.random.default_rng(7)
n = 2000
W = rng.normal(0, 1, n)
T = (rng.random(n) < 1/(1+np.exp(-0.8*W))).astype(float)
Y = 2.0*T + 1.5*W + rng.normal(0, 0.5, n)   # true effect 2.0
df = pd.DataFrame({"W": W, "T": T, "Y": Y})
model = CausalModel(data=df, treatment="T", outcome="Y",
                    graph="digraph { W -> T; W -> Y; T -> Y; }")
identified = model.identify_effect(proceed_when_unidentifiable=True)
estimate = model.estimate_effect(identified, method_name="backdoor.linear_regression")
val = float(estimate.value)
assert 1.5 < val < 2.5, val
print("PASS dowhy", md.version("dowhy"), "true_effect 2.0 estimated", round(val, 4))
'''
SMOKES["econml"] = '''
import importlib.metadata as md
import numpy as np
from econml.dml import LinearDML
from sklearn.linear_model import LinearRegression, LogisticRegression
rng = np.random.default_rng(11)
n = 800
X = rng.normal(0, 1, (n, 2))
W = rng.normal(0, 1, (n, 1))
prop = 1/(1+np.exp(-(0.5*W[:,0] + 0.3*X[:,0])))
T = (rng.random(n) < prop).astype(float)
theta = 1.0 + X[:, 0]
Y = theta*T + W[:,0] + 0.5*X[:,1] + rng.normal(0, 0.5, n)
est = LinearDML(model_y=LinearRegression(), model_t=LogisticRegression(max_iter=1000),
                discrete_treatment=True, cv=3, random_state=0)
est.fit(Y, T, X=X, W=W)
cate = np.asarray(est.effect(X)).ravel()
assert cate.shape == (n,), cate.shape
assert np.isfinite(cate).all()
corr = float(np.corrcoef(cate, theta)[0,1])
assert corr > 0.5, corr
print("PASS econml", md.version("econml"), "LinearDML cate_shape", cate.shape,
      "cate_mean", round(float(cate.mean()),4), "corr_true_theta", round(corr,4))
'''
SMOKES["mlflow"] = '''
import os, tempfile, importlib.metadata as md
os.environ["MLFLOW_ALLOW_FILE_STORE"] = "true"
tmp = tempfile.mkdtemp(prefix="mlflow-smoke-")
import mlflow
from mlflow.tracking import MlflowClient
uri = "file://" + os.path.join(tmp, "mlruns")
mlflow.set_tracking_uri(uri)
mlflow.set_experiment("u3-synthetic")
with mlflow.start_run() as run:
    mlflow.log_param("alpha", "0.5")
    mlflow.log_metric("score", 0.875)
    run_id = run.info.run_id
client = MlflowClient(tracking_uri=uri)
got = client.get_run(run_id)
assert got.data.params.get("alpha") == "0.5", got.data.params
assert abs(got.data.metrics.get("score", -1) - 0.875) < 1e-9, got.data.metrics
print("PASS mlflow", md.version("mlflow"), "file-store tmp run", run_id,
      "param alpha=0.5 metric score", got.data.metrics["score"])
'''
SMOKES["akshare"] = '''
# Import + function-registry inspect ONLY. No network fetch of any kind.
import importlib.metadata as md
import akshare as ak
names = [n for n in dir(ak) if not n.startswith("_")]
funcs = [n for n in names if callable(getattr(ak, n, None))]
assert len(funcs) > 500, len(funcs)
sample = [n for n in ("stock_zh_a_hist", "index_zh_a_hist", "stock_us_hist") if n in funcs]
print("PASS akshare", md.version("akshare"), "public_names", len(names),
      "public_callables", len(funcs), "known_present", sample, "import-only no-network")
'''
SMOKES["gpt-researcher"] = '''
# Import + construction attempt without keys. NO research run, no network.
import importlib.metadata as md
import gpt_researcher
from gpt_researcher import GPTResearcher
constructed = False; detail = ""
try:
    r = GPTResearcher(query="synthetic offline smoke query", report_type="research_report")
    constructed = True
    detail = type(r).__name__ + " query=" + str(getattr(r, "query", "?"))
except Exception as e:
    detail = type(e).__name__ + ": " + str(e)[:300]
print("PASS gpt-researcher", md.version("gpt-researcher"),
      "import_ok constructed_without_keys", constructed, detail)
'''

QUAL = {
 "dowhy": "full synthetic causal estimate (DAG + backdoor linear regression)",
 "econml": "full synthetic LinearDML CATE estimation",
 "mlflow": "local file-store tracking log/read-back in tmp, no server",
 "akshare": "import-only qualification (function-registry inspect, no network fetch)",
 "gpt-researcher": "import + construction-without-keys attempt only, no research run (see smoke_output for constructed flag)",
}

ITEMS = [
    ("py-why/dowhy", "dowhy", "dowhy==0.14", "dowhy"),
    ("py-why/EconML", "econml", "econml==0.17.1", "econml"),
    ("mlflow/mlflow", "mlflow", "mlflow==3.19.0", "mlflow"),
    ("akfamily/akshare", "akshare", "akshare==1.21.2", "akshare"),
    ("assafelovic/gpt-researcher", "gpt-researcher", "gpt-researcher==0.17.0", "gpt-researcher"),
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

def run(cmd, timeout, size_guard_dir=None):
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
    return p.returncode, (out or "")[-3000:]

def finish(res, t0, venv=None):
    res["seconds"] = round(time.time() - t0, 1)
    if venv and venv.exists() and "venv_gb" not in res:
        res["venv_gb"] = round(dir_bytes(venv) / 1024**3, 2)
    return res

def one(item, install=True, smoke=True):
    slug, dirname, spec, pin_name = item; t0 = time.time()
    base = ROOT / "activated" / dirname; venv = base / "venv"
    base.mkdir(parents=True, exist_ok=True)
    res = dict(artifact=slug, dir=dirname, package=spec, pinned=None,
               status="fail", stage="venv",
               route=f"pip install --only-binary=:all: --no-cache-dir {spec}",
               venv_gb=None, smoke_output=None,
               qualification=QUAL[dirname])
    try:
        if install:
            if not (venv / "bin/python").exists():
                rc, out = run([sys.executable, "-m", "venv", str(venv)], 300)
                if rc: res["error"] = out; return finish(res, t0)
            pip = [str(venv / "bin/pip"), "install", "--only-binary=:all:",
                   "--disable-pip-version-check", "--no-cache-dir", "-q",
                   "--timeout", "120", "--retries", "5"]
            res["stage"] = "pip_install_wheel_only"
            rc, out = run(pip + [spec], 1500, size_guard_dir=venv)
            if rc: res["error"] = out; return finish(res, t0, venv)
        rc, freeze = run([str(venv / "bin/pip"), "freeze"], 120)
        if rc == 0:
            (base / "requirements.lock.txt").write_text(freeze)
            hits = [l for l in freeze.splitlines()
                    if l.lower().startswith(pin_name.lower() + "==")
                    or l.lower().startswith(pin_name.lower() + " @ ")]
            res["pinned"] = hits[0] if hits else None
        res["venv_gb"] = round(dir_bytes(venv) / 1024**3, 2)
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
                       str(venv / "bin/python"), "-B", str(smoke_path)], 600)
        res["smoke_output"] = out.strip()[-1500:]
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
                  (r.get("smoke_output") or "")[:250].replace("\n", " "),
                  ((r.get("error") or "")[:500].replace("\n", " ") if r["status"] not in ("pass","installed") else ""),
                  flush=True)
    out = ROOT / "ultra/wave-u3-laneB.json"
    prev = json.loads(out.read_text()) if out.exists() and only else []
    merged = {r["dir"]: r for r in prev}; merged.update({r["dir"]: r for r in results})
    ordered = [merged[i[1]] for i in ITEMS if i[1] in merged]
    out.write_text(json.dumps(ordered, indent=1))
    print("PASS", sum(r["status"] == "pass" for r in results), "/", len(results), "->", out)

if __name__ == "__main__":
    main()
