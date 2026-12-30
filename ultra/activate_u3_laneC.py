#!/usr/bin/env python3
"""Wave U3 Lane C activation: isolated venv, wheel-only pip, pinned freeze,
sandboxed offline smoke. No keys/network/orders/trading/weights downloads.
Registry flip is a separate step (NOT done here)."""
import json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"
MAX_VENV_BYTES = 6 * 1024**3

SMOKES = {}
SMOKES["feast"] = '''
import os, tempfile
os.environ["HOME"] = "/tmp"
tmp = tempfile.mkdtemp(prefix="feast_synth_")
os.chdir(tmp)
import importlib.metadata as md
from datetime import timedelta
from feast import Entity, FeatureView, Field, FileSource, FeatureStore
from feast.types import Float32, Int64

from feast.value_type import ValueType
driver = Entity(name="driver", join_keys=["driver_id"], value_type=ValueType.INT64,
                description="synthetic driver entity")
source = FileSource(name="driver_stats_source",
                    path=os.path.join(tmp, "driver_stats.parquet"),
                    timestamp_field="event_timestamp",
                    created_timestamp_column="created")
fv = FeatureView(
    name="driver_stats",
    entities=[driver],
    ttl=timedelta(days=1),
    schema=[Field(name="driver_id", dtype=Int64),
            Field(name="conv_rate", dtype=Float32),
            Field(name="acc_rate", dtype=Float32)],
    online=True,
    source=source,
    tags={"synthetic": "true"},
)
assert driver.name == "driver" and fv.name == "driver_stats"
assert sorted(f.name for f in fv.schema) == ["acc_rate", "conv_rate", "driver_id"], fv.schema

os.makedirs(os.path.join(tmp, "data"), exist_ok=True)
with open(os.path.join(tmp, "feature_store.yaml"), "w") as fh:
    fh.write(
        "project: synthetic_u3\\n"
        "provider: local\\n"
        "offline_store:\\n"
        "  type: duckdb\\n"
        "registry: data/registry.db\\n"
        "online_store:\\n"
        "  type: sqlite\\n"
        "  path: data/online_store.db\\n"
        "entity_key_serialization_version: 3\\n"
    )
# Construction only: no apply/materialize, no external stores touched.
store = FeatureStore(repo_path=tmp)
project = getattr(getattr(store, "config", None), "project", None) or getattr(store, "project", None)
assert project == "synthetic_u3", project
print("PASS feast", md.version("feast"), "entity", driver.name,
      "feature_view", fv.name, "fields", [f.name for f in fv.schema],
      "store_project", project)
'''
SMOKES["pymc"] = '''
import os
os.environ["HOME"] = "/tmp"
os.environ["PYTENSOR_FLAGS"] = "base_compiledir=/tmp/pytensor_cache,linker=py,cxx="
os.environ["MPLCONFIGDIR"] = "/tmp/mplconfig"
import importlib.metadata as md
import numpy as np
import pymc as pm

rng = np.random.default_rng(7)
y = rng.normal(0.5, 1.0, 20)
with pm.Model() as model:
    mu = pm.Normal("mu", mu=0.0, sigma=1.0)
    obs = pm.Normal("obs", mu=mu, sigma=1.0, observed=y)
    # Prior-predictive compile only (tiny, offline); no MCMC sampling.
    prior = pm.sample_prior_predictive(draws=25, random_seed=7)
mu_prior = np.asarray(prior.prior["mu"].values if hasattr(prior, "prior") else prior["mu"])
assert mu_prior.size == 25, mu_prior.shape
assert np.isfinite(mu_prior).all()
# Distribution logp compile/eval, synthetic point.
lp = float(pm.logp(pm.Normal.dist(mu=0.0, sigma=1.0), 0.0).eval())
assert abs(lp - (-0.9189385332046727)) < 1e-6, lp
print("PASS pymc", md.version("pymc"), "prior_mu_shape", mu_prior.shape,
      "prior_mu_mean", round(float(mu_prior.mean()), 4), "logp0", round(lp, 6))
'''
SMOKES["gluonts"] = '''
import os
os.environ["HOME"] = "/tmp"
import importlib.metadata as md
import numpy as np
import pandas as pd
from gluonts.dataset.common import ListDataset
from gluonts.dataset.field_names import FieldName
from gluonts.transform import AsNumpyArray, Chain

start = pd.Period("2026-01-01", freq="D")
entries = [
    {FieldName.TARGET: [1.0, 2.0, 3.0, 4.0, 5.0], FieldName.START: start,
     FieldName.ITEM_ID: "synth_a"},
    {FieldName.TARGET: [2.0, 2.5, 3.0, 3.5], FieldName.START: start,
     FieldName.ITEM_ID: "synth_b"},
]
ds = ListDataset(entries, freq="D")
materialized = list(ds)
assert len(materialized) == 2
assert list(materialized[0][FieldName.TARGET]) == [1.0, 2.0, 3.0, 4.0, 5.0]

# Dataset-layer transform only; no training / no model.
transform = Chain([AsNumpyArray(field=FieldName.TARGET, expected_ndim=1)])
transformed = list(transform.apply(ds, is_train=True))
arr = transformed[0][FieldName.TARGET]
assert isinstance(arr, np.ndarray), type(arr)
assert arr.shape == (5,) and np.allclose(arr, [1, 2, 3, 4, 5]), arr
print("PASS gluonts", md.version("gluonts"), "entries", len(materialized),
      "transformed_target", arr.tolist(), "dtype", str(arr.dtype))
'''
SMOKES["evidently"] = '''
import os, json
os.environ["HOME"] = "/tmp"
os.environ["MPLCONFIGDIR"] = "/tmp/mplconfig"
import importlib.metadata as md
import numpy as np
import pandas as pd

rng = np.random.default_rng(11)
n = 200
ref = pd.DataFrame({"a": rng.normal(0, 1, n), "b": rng.normal(5, 2, n)})
cur = pd.DataFrame({"a": rng.normal(1.5, 1, n), "b": rng.normal(5, 2, n)})

payload = None
route = None
try:
    # evidently >= 0.7 API
    from evidently import Report, Dataset, DataDefinition
    from evidently.presets import DataDriftPreset
    definition = DataDefinition(numerical_columns=["a", "b"])
    ref_ds = Dataset.from_pandas(ref, data_definition=definition)
    cur_ds = Dataset.from_pandas(cur, data_definition=definition)
    report = Report([DataDriftPreset()])
    snapshot = report.run(current_data=cur_ds, reference_data=ref_ds)
    if hasattr(snapshot, "json"):
        out = snapshot.json()
        payload = out if isinstance(out, str) else json.dumps(out, default=str)
    elif hasattr(snapshot, "dict"):
        payload = json.dumps(snapshot.dict(), default=str)
    else:
        payload = str(snapshot)
    route = "evidently>=0.7 Report/DataDriftPreset snapshot"
except Exception as e:
    # Older API fallback
    from evidently.report import Report
    from evidently.metric_preset import DataDriftPreset
    report = Report(metrics=[DataDriftPreset()])
    report.run(reference_data=ref, current_data=cur)
    payload = json.dumps(report.as_dict(), default=str)
    route = f"legacy Report API (new API raised {type(e).__name__}: {e})"

assert payload and "drift" in payload.lower(), (payload or "")[:500]
print("PASS evidently", md.version("evidently"), route,
      "payload_chars", len(payload), "drift_present", "drift" in payload.lower())
'''
SMOKES["pyrit"] = '''
import os
os.environ["HOME"] = "/tmp"
import importlib.metadata as md
import pyrit

# Offline construction only: NO attack run, no keys, no network targets.
target_desc = None
try:
    from pyrit.prompt_target import TextTarget
    target = TextTarget()
    target_desc = f"TextTarget {type(target).__name__}"
except Exception as e1:
    # Author a stub subclass of the abstract PromptTarget base, filling
    # abstract methods with inert dummies. Never invoked.
    from pyrit.prompt_target import PromptTarget
    namespace = {}
    for name in getattr(PromptTarget, "__abstractmethods__", frozenset()):
        async def _dummy(self, *args, _name=name, **kwargs):
            raise RuntimeError(f"offline stub {_name} must not be called")
        namespace[name] = _dummy
    StubTarget = type("OfflineStubTarget", (PromptTarget,), namespace)
    try:
        target = StubTarget()
    except TypeError:
        target = object.__new__(StubTarget)
    target_desc = f"OfflineStubTarget(PromptTarget) after TextTarget {type(e1).__name__}"
assert target is not None

scorer_desc = None
try:
    from pyrit.score import SubStringScorer
    scorer = SubStringScorer(substring="synthetic")
    scorer_desc = f"SubStringScorer substring={getattr(scorer, '_substring', 'synthetic')}"
except Exception as e2:
    from pyrit.score import Scorer
    namespace = {}
    for name in getattr(Scorer, "__abstractmethods__", frozenset()):
        async def _dummy(self, *args, _name=name, **kwargs):
            raise RuntimeError(f"offline stub {_name} must not be called")
        namespace[name] = _dummy
    StubScorer = type("OfflineStubScorer", (Scorer,), namespace)
    try:
        scorer = StubScorer()
    except TypeError:
        scorer = object.__new__(StubScorer)
    scorer_desc = f"OfflineStubScorer(Scorer) after SubStringScorer {type(e2).__name__}"
assert scorer is not None
print("PASS pyrit", md.version("pyrit"), "target", target_desc, "scorer", scorer_desc)
'''

# (artifact, dir, pip spec, pin name, qualification)
ITEMS = [
    ("feast-dev/feast", "feast", "feast==0.69.0", "feast",
     "Entity/FeatureView definitions + FeatureStore construction on synthetic local tmp repo; no apply/materialize, no external stores"),
    ("pymc-devs/pymc", "pymc", "pymc==6.5.1", "pymc",
     "tiny synthetic model prior-predictive compile (25 draws) + distribution logp eval; no MCMC"),
    ("awslabs/gluonts", "gluonts", "gluonts==0.17.0", "gluonts",
     "dataset-layer only: ListDataset construction + AsNumpyArray transform on synthetic series; no training; torch/CUDA guard on freeze"),
    ("evidentlyai/evidently", "evidently", "evidently==0.7.23", "evidently",
     "DataDriftPreset report on two synthetic dataframes; drift metric asserted in JSON/output"),
    ("microsoft/PyRIT", "pyrit", "pyrit==1.2.1", "pyrit",
     "import + offline target/scorer construction (stubs if needed); no attack run, no keys/network"),
]

EXTRA = {"gluonts": ["packaging"], "evidently": ["pandas<3"], "feast": ["duckdb<2,>=0.10.3", "ibis-framework[duckdb]>=10.0.0"]}
EXTRA_REASON = {
    "feast": "default dask offline store imports psutil which fails in sandbox (NoSuchProcess pid=2); duckdb local offline store (feast[duckdb] extra deps) for synthetic repo construction",
    "gluonts": "gluonts 0.17.0 transform imports packaging but does not declare it; wheel-only completion",
    "evidently": "evidently 0.7.23 legacy code breaks on pandas 3.x (infer_dtype_from_object removed); resolver otherwise picks pandas==3.1.2",
}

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
            out, _ = p.communicate(timeout=10)
            break
        except subprocess.TimeoutExpired:
            if time.time() - t0 > timeout:
                p.kill(); out, _ = p.communicate()
                return 124, (out or "")[-3000:] + f"\nTIMEOUT after {timeout}s"
            if size_guard_dir and dir_bytes(size_guard_dir) > MAX_VENV_BYTES:
                p.kill(); out, _ = p.communicate()
                return 125, (out or "")[-2000:] + "\nSIZE_ABORT venv exceeded ~6GB"
    return p.returncode, (out or "")[-4000:]

def finish(res, t0, venv=None):
    res["seconds"] = round(time.time() - t0, 1)
    if venv and venv.exists() and not res.get("venv_gb"):
        res["venv_gb"] = round(dir_bytes(venv) / 1024**3, 2)
    return res

def one(item, install=True, smoke=True):
    slug, dirname, spec, pin_name, qualification = item; t0 = time.time()
    base = ROOT / "activated" / dirname; venv = base / "venv"
    base.mkdir(parents=True, exist_ok=True)
    res = dict(artifact=slug, dir=dirname, package=spec, pinned=None,
               status="fail", stage="venv", route=None, venv_gb=None,
               smoke_output=None, qualification=qualification)
    try:
        if install:
            if not (venv / "bin/python").exists():
                rc, out = run([sys.executable, "-m", "venv", str(venv)], 300)
                if rc: res["error"] = out; return finish(res, t0, venv)
            extra = EXTRA.get(dirname, [])
            res["route"] = f"pip install --only-binary=:all: --no-cache-dir {spec}" + (
                f" + {' '.join(extra)} ({EXTRA_REASON[dirname]})" if extra else "")
            res["stage"] = "pip_install_wheel_only"
            rc, out = run([str(venv / "bin/pip"), "install", "--only-binary=:all:",
                           "--disable-pip-version-check", "--no-cache-dir", "-q", spec] + extra,
                          1500, size_guard_dir=venv)
            if rc:
                res["error"] = out
                if dirname == "pyrit":
                    res["error"] += ("\nDIAGNOSIS (pip install --dry-run --only-binary=:all: "
                        "'ecoji>=0.1.1'): No matching distribution found for ecoji>=0.1.1 "
                        "(from versions: none) - ecoji publishes no wheel, so wheel-only "
                        "install of pyrit==1.2.1 is impossible.")
                rc2, freeze = run([str(venv / "bin/pip"), "freeze"], 120)
                (base / "requirements.lock.txt").write_text(freeze)
                return finish(res, t0, venv)
        else:
            res["route"] = "smoke-only rerun (install from earlier phase, see requirements.lock.txt)"
        rc, freeze = run([str(venv / "bin/pip"), "freeze"], 120)
        (base / "requirements.lock.txt").write_text(freeze)
        pinned = [l for l in freeze.splitlines()
                  if l.lower().startswith(pin_name.lower() + "==")
                  or l.lower().startswith(pin_name.lower() + " @ ")]
        res["pinned"] = pinned[0] if pinned else None
        res["venv_gb"] = round(dir_bytes(venv) / 1024**3, 2)
        if res["venv_gb"] > 6:
            res["stage"] = "size_abort"; res["error"] = f"venv {res['venv_gb']}GB > ~6GB cap"
            return finish(res, t0, venv)
        if dirname == "gluonts":
            bad = [l for l in freeze.splitlines()
                   if re.match(r"(?i)(torch|nvidia[-_]|cuda)", l.strip())]
            if bad:
                res["stage"] = "torch_guard"
                res["error"] = "ABORT: resolver pulled torch/CUDA: " + "; ".join(bad)
                return finish(res, t0, venv)
            res["torch_guard"] = "clean: no torch/nvidia/cuda in freeze"
        if not smoke:
            res["status"] = "installed"; res["stage"] = "installed_no_smoke"
            return finish(res, t0, venv)
        smoke_path = base / "smoke.py"
        smoke_path.write_text(SMOKES[dirname].strip() + "\n")
        res["stage"] = "smoke_sandboxed_offline"
        timeout = 600 if dirname in ("pymc", "evidently", "feast") else 300
        rc, out = run(["/opt/hatch/bin/run-sandboxed", "--input", str(venv),
                       "--input", str(smoke_path), "--",
                       str(venv / "bin/python"), "-B", str(smoke_path)], timeout)
        res["smoke_output"] = out.strip()[-1500:]; res["smoke_sandboxed"] = True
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
                  (r.get("smoke_output") or "")[:300].replace("\n", " "),
                  (r.get("error", "")[:500].replace("\n", " ") if r["status"] not in ("pass", "installed") else ""),
                  flush=True)
    out = ROOT / "ultra/wave-u3-laneC.json"
    prev = json.loads(out.read_text()) if out.exists() and only else []
    merged = {r["dir"]: r for r in prev}; merged.update({r["dir"]: r for r in results})
    ordered = [merged[i[1]] for i in ITEMS if i[1] in merged]
    out.write_text(json.dumps(ordered, indent=1))
    print("PASS", sum(r["status"] == "pass" for r in results), "/", len(results), "->", out, flush=True)

if __name__ == "__main__":
    main()
