#!/usr/bin/env python3
"""Wave U2 lane B activation: isolated venv, wheel-only pip, pinned freeze,
sandboxed offline smoke. No keys, no orders, no network in smoke.
Registry flip is a separate step after PASS (not done here)."""
import json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path.home() / "workspace/pocket-to-infinity"

SMOKES = {}
SMOKES["datafusion"] = '''
from importlib.metadata import version
from datafusion import SessionContext
ctx = SessionContext()
batches = ctx.sql(
    "SELECT sym, AVG(px) AS m FROM (VALUES ('ES',100.0),('ES',102.0),('NQ',200.0)) "
    "AS t(sym,px) GROUP BY sym ORDER BY sym"
).collect()
data = [r for b in batches for r in b.to_pylist()]
assert data == [{"sym": "ES", "m": 101.0}, {"sym": "NQ", "m": 200.0}], data
print("PASS datafusion", version("datafusion"), data)
'''
SMOKES["scipy"] = '''
import numpy as np, scipy
from scipy import optimize, stats
res = optimize.minimize(lambda x: (x[0]-2)**2 + (x[1]+1)**2, x0=np.array([0.0, 0.0]))
assert res.success and np.allclose(res.x, [2.0, -1.0], atol=1e-4), res.x
assert abs(stats.norm.cdf(0.0) - 0.5) < 1e-12
lr = stats.linregress([1, 2, 3, 4], [2, 4, 6, 8])
assert abs(lr.slope - 2.0) < 1e-9 and abs(lr.rvalue - 1.0) < 1e-9, lr
print("PASS scipy", scipy.__version__, np.round(res.x, 6).tolist(), "slope", lr.slope)
'''
SMOKES["darts"] = '''
from importlib.metadata import version
import numpy as np, pandas as pd
from darts import TimeSeries
from darts.models import NaiveMean
idx = pd.date_range("2026-01-01", periods=12, freq="D")
vals = np.array([100.,102,101,103,102,104,103,105,104,106,105,107])
ts = TimeSeries.from_times_and_values(idx, vals)
model = NaiveMean()
model.fit(ts)
fc = model.predict(3)
out = [float(v) for v in fc.values().flatten()]
assert len(out) == 3 and all(abs(v - float(vals.mean())) < 1e-6 for v in out), out
print("PASS darts", version("darts"), "naive-mean forecast", out, "series mean", float(vals.mean()))
'''
SMOKES["mem0ai"] = '''
import os
from importlib.metadata import version
# Scrubbed env: no provider keys may be present for this offline smoke.
assert "OPENAI_API_KEY" not in os.environ
import mem0
from mem0 import Memory
try:
    from mem0.configs.base import MemoryConfig
except ImportError:
    from mem0 import MemoryConfig
# Config-object construction only: Memory() would init LLM/embedder/vector
# store (keys/network), so it is deliberately NOT constructed here.
cfg = MemoryConfig()
fields = getattr(cfg, "model_fields", None) or getattr(cfg, "__fields__", {})
assert fields, cfg
assert callable(Memory)
print("PASS mem0ai", version("mem0ai"), "Memory class importable, MemoryConfig fields",
      sorted(fields), "no Memory() constructed, no keys, no network")
'''
SMOKES["pyarrow"] = '''
import pyarrow as pa
t = pa.table({"sym": ["ES", "ES", "NQ"], "px": [100.0, 102.0, 200.0]})
sink = pa.BufferOutputStream()
with pa.ipc.new_stream(sink, t.schema) as w:
    w.write_table(t)
t2 = pa.ipc.open_stream(sink.getvalue()).read_all()
assert t2.equals(t), t2
assert t2.column("px").to_pylist() == [100.0, 102.0, 200.0]
agg = t.group_by("sym").aggregate([("px", "mean")]).sort_by("sym")
assert agg.column("px_mean").to_pylist() == [101.0, 200.0], agg
print("PASS pyarrow", pa.__version__, "ipc roundtrip rows", t2.num_rows,
      "group means", agg.column("px_mean").to_pylist())
'''
SMOKES["ruff"] = '''
import subprocess
from importlib.metadata import version
from pathlib import Path
base = Path(__file__).parent
ruff = base / "venv" / "bin" / "ruff"
snippet = base / "snippet.py"
assert ruff.exists() and snippet.exists(), (ruff, snippet)
p = subprocess.run([str(ruff), "check", "--isolated", "--no-cache", str(snippet)],
                   capture_output=True, text=True, timeout=120)
out = p.stdout + p.stderr
assert p.returncode == 1, (p.returncode, out)
assert "F401" in out, out
print("PASS ruff", version("ruff"), "exit", p.returncode, "found F401 on synthetic snippet")
print(out.strip()[:500])
'''

# (artifact slug, activated dir, pip package, smoke key)
ITEMS = [
    ("apache/datafusion", "datafusion", "datafusion", "datafusion"),
    ("scipy/scipy", "scipy", "scipy", "scipy"),
    ("unit8co/darts", "darts", "darts", "darts"),
    ("mem0ai/mem0", "mem0ai", "mem0ai", "mem0ai"),
    ("apache/arrow", "pyarrow", "pyarrow", "pyarrow"),
    ("astral-sh/ruff", "ruff", "ruff", "ruff"),
]

SECRET_RE = re.compile(r"(API_KEY|TOKEN|SECRET)", re.I)

def scrubbed_env():
    env = {k: v for k, v in os.environ.items() if not SECRET_RE.search(k)}
    env["TMPDIR"] = str(ROOT / "ultra/tmp")
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env

def run(cmd, timeout):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=scrubbed_env())
    return p.returncode, (p.stdout + p.stderr)[-3000:]

def venv_mb(venv):
    total = 0
    for dp, _dn, fn in os.walk(venv):
        for f in fn:
            try:
                total += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
    return round(total / 1e6, 1)

def one(item):
    slug, dirname, pkg, smoke = item
    t0 = time.time()
    base = ROOT / "activated" / dirname
    venv = base / "venv"
    base.mkdir(parents=True, exist_ok=True)
    (ROOT / "ultra/tmp").mkdir(parents=True, exist_ok=True)
    res = dict(artifact=slug, dir=dirname, package=pkg, status="fail", stage="venv",
               pinned=[], smoke_output="", error=None, smoke_sandboxed=True)
    try:
        if not (venv / "bin/python").exists():
            rc, out = run([sys.executable, "-m", "venv", str(venv)], 300)
            if rc:
                res["error"] = out
                return res
        res["stage"] = "pip_install_wheel_only"
        rc, out = run([str(venv / "bin/pip"), "install", "--only-binary=:all:",
                       "--disable-pip-version-check", "-q", pkg], 900)
        if rc:
            res["error"] = out
            return res
        rc, freeze = run([str(venv / "bin/pip"), "freeze"], 120)
        (base / "requirements.lock.txt").write_text(freeze)
        norm = pkg.lower().replace("_", "-")
        res["pinned"] = [l for l in freeze.splitlines()
                         if l.split("==")[0].strip().lower().replace("_", "-") == norm]
        smoke_path = base / "smoke.py"
        smoke_path.write_text(SMOKES[smoke].strip() + "\n")
        extra_inputs = []
        if dirname == "ruff":
            snippet = base / "snippet.py"
            snippet.write_text("import os\n\nx = 1\n")
            extra_inputs = ["--input", str(snippet)]
        res["stage"] = "smoke_sandboxed_offline"
        rc, out = run(["/opt/hatch/bin/run-sandboxed", "--input", str(venv),
                       "--input", str(smoke_path)] + extra_inputs +
                      ["--", str(venv / "bin/python"), "-B", str(smoke_path)], 300)
        res["smoke_output"] = out.strip()[-1500:]
        if rc or "PASS" not in out:
            res["error"] = out
            return res
        res["status"] = "pass"
        res["stage"] = "done"
        res["error"] = None
    except subprocess.TimeoutExpired:
        res["error"] = f"timeout at {res['stage']}"
    except Exception as e:
        res["error"] = repr(e)
    finally:
        res["seconds"] = round(time.time() - t0, 1)
        if venv.exists():
            res["venv_mb"] = venv_mb(venv)
    return res

def main():
    only = sys.argv[1:] or None
    items = [i for i in ITEMS if not only or i[1] in only]
    results = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(one, i): i for i in items}
        for f in as_completed(futs):
            r = f.result()
            results.append(r)
            print(r["status"].upper(), r["dir"], r.get("pinned"),
                  r.get("smoke_output", "")[:200].replace("\n", " "),
                  ((r.get("error") or "")[:400].replace("\n", " ") if r["status"] != "pass" else ""),
                  f"{r.get('seconds')}s", flush=True)
    out = ROOT / "ultra/wave-u2-laneB.json"
    prev = json.loads(out.read_text()) if out.exists() and only else []
    merged = {r["dir"]: r for r in prev}
    merged.update({r["dir"]: r for r in results})
    ordered = [merged[i[1]] for i in ITEMS if i[1] in merged]
    out.write_text(json.dumps(ordered, indent=1))
    print("PASS", sum(r["status"] == "pass" for r in results), "/", len(results))

if __name__ == "__main__":
    main()
