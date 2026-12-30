"""Benchmark a fresh-clone, one-turn task request. No model or external service is used."""
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT / "tests"))
import test_task_holdout as frozen
from ultra.bundle import verify

FROZEN = "666a5180929c08061959db73bbab7973f2bc8cb497c10cf5b9a9842d7c5a6050"
BASE = "ac6f6991bfb91a462a7c1058a2b897037c8a91cf"
HASH = lambda path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
RUNS = []


def invoke(script, args, request=None):
    with tempfile.TemporaryDirectory() as td:
        env = dict(HOME=td, TMPDIR=td, PATH=os.defpath, LANG="C.UTF-8")
        if shutil.which("node"):
            env["PATH"] = str(Path(shutil.which("node")).resolve().parent)+os.pathsep+os.defpath
        started=time.perf_counter()
        p=subprocess.run([sys.executable,"-I","-B",str(ROOT/script),*args],
                         input=json.dumps(request).encode(),capture_output=True,
                         env=env,cwd=td,timeout=40)
        elapsed=round((time.perf_counter()-started)*1000,2)
        if p.returncode not in (0,3,4):
            raise RuntimeError("Unexpected CLI exit "+str(p.returncode))
        return json.loads(p.stdout),elapsed


class Comparison(frozen.Holdout):
    """Run the same frozen assertions, exposing no caller data to external systems."""
    def solve(self,goal,inputs,expected="TASK_EXECUTED",**extra):
        suggestion, before = invoke("pocket.py", ["suggest",goal,"--max-bytes","900"])
        self.assertEqual(suggestion["dispatches"],0)
        # Time the whole new CLI, including report generation and ZIP validation.
        with tempfile.TemporaryDirectory() as td:
            bundle = Path(td)/"out.zip"
            r, after = invoke("solve.py", ["task","--run","--bundle",str(bundle)],
                              dict(goal=goal,inputs=inputs,**extra))
            self.assertEqual(r["status"],expected)
            self.assertEqual(bundle.exists(),expected!="TASK_BLOCKED")
            if bundle.exists():
                v = verify(bundle.read_bytes())
                self.assertEqual(v["status"],"VERIFIED")
                self.assertEqual(v["sha256"],r["bundle"]["sha256"])
        value=super().solve(goal,inputs,expected,**extra)
        self.assertEqual(value["status"],r["status"])
        self.assertEqual(value["receipts"],r["receipts"])
        self.assertEqual(value.get("artifacts"),r.get("artifacts"))
        self.assertEqual(value["summary"],r["summary"])
        RUNS.append(dict(case=self._testMethodName,baseline_action=suggestion["action"],
                         baseline_dispatches=suggestion["dispatches"],baseline_ms=before,
                         outcome=expected,after_ms=after,bundle_sha256=r.get("bundle",{}).get("sha256"),
                         executions=sum(rec["status"]=="EXECUTED" for rec in r["receipts"])))
        return value


def main():
    if HASH("tests/test_task_holdout.py")!=FROZEN:
        raise ValueError("Frozen scenario file changed")
    outcome=unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(Comparison))
    if not outcome.wasSuccessful() or len(RUNS)!=18:
        raise SystemExit(1)
    # Positive control on an explicitly programmed, already working baseline workflow.
    recipe=json.loads((ROOT/"examples/compare.json").read_text())
    baseline,before=invoke("pocket.py",["workflow","-","--run"],recipe)
    if baseline["status"]!="EXECUTED":
        raise ValueError("Baseline control failed")
    old={x["name"]:x["receipt"]["result"] for x in baseline["steps"]}
    values=recipe["steps"][0]["args"]["values"]
    data={"values":values,"holdout":len(old["last"]["actual"])}
    current,after=invoke("solve.py",["execute","series.backtest","--run"],data)
    scores={x["method"]:x["mae"] for x in current["result"]["metrics"]}
    for name in ("last","drift"):
        if not math.isclose(old[name+"_score"]["mae"],scores[name],rel_tol=1e-12):
            raise ValueError("Metric mismatch")
    print(json.dumps({
        "baseline":BASE,"holdout_sha256":FROZEN,
        "inputs":{p:HASH(p) for p in ["pocket.py","offline_cli.py","offline/manifest.json","examples/compare.json"]},
        "method":"Existing goal suggestion vs a local task request with structured inputs. Different interfaces. No host model comparison.",
        "external_requests":0,"provider_cost_usd":0,
        "control":dict(legacy_workflow=baseline["status"],legacy_steps=len(baseline["steps"]),
                       legacy_ms=before,backtest_ms=after,holdout=data["holdout"],
                       confirmed_equal_mae={n:scores[n] for n in ("last","drift")}),
        "summary":dict(scenarios=len(RUNS),assertion_failures=0,
                       before_dispatches=sum(x["baseline_dispatches"] for x in RUNS),
                       before_ms=round(sum(x["baseline_ms"] for x in RUNS),2),
                       after_ms=round(sum(x["after_ms"] for x in RUNS),2),
                       after_executed=sum(x["outcome"]=="TASK_EXECUTED" for x in RUNS),
                       after_partial=sum(x["outcome"]=="TASK_PARTIAL" for x in RUNS),
                       after_blocked=sum(x["outcome"]=="TASK_BLOCKED" for x in RUNS)),
        "cases":RUNS},indent=2))


if __name__=="__main__":
    main()
