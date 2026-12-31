"""Offline actual CLI, independent projection and group-lock assertions."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from portable_lattice.l11.e05 import workflow

FILE=Path(__file__).with_name("example.json")
def req():
    return json.loads(FILE.read_bytes())
def cli(raw):
    return subprocess.run([sys.executable,"-m","portable_lattice.l11.e05.workflow"],
                          input=raw,capture_output=True,check=False)
def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode()).hexdigest()

class WorkflowTest(unittest.TestCase):
    def test_sample(self):
        raw=FILE.read_bytes()
        cp=cli(raw)
        self.assertEqual(cp.returncode,0,cp.stderr)
        self.assertEqual(cp.stdout,cli(raw).stdout)
        rep=json.loads(cp.stdout)
        self.assertEqual(rep["request_sha256"],hashlib.sha256(raw).hexdigest())
        self.assertFalse(rep["representativeness_verified"])
        self.assertFalse(rep["training_performed"])
        projection=rep["projection"]
        self.assertEqual(projection["roster_without_known_records"],["u","z"])
        self.assertEqual(projection["counts"],{"roster":5,"waves":3,"supplied_rows":9,
            "projected_known":7,"reported_unknown_eligibility":2,"unreported_cells":6,
            "eligible_observed":4,"eligible_missing_no_response":1,"eligible_missing_excluded":1,"ineligible":1})
        first=rep["survey_by_wave"][0]["receipt"]["result"]
        self.assertEqual(first["total_records"],4)
        self.assertEqual(first["fractions"]["eligible_complete"]["numerator"],1)
        self.assertEqual(first["fractions"]["eligible_complete"]["denominator"],2)
        self.assertEqual(first["eligibility_counts"]["unknown"],1)
        attr=rep["attrition"]["result"]
        self.assertEqual(attr["counts"]["ids"],3)
        self.assertEqual(attr["counts"]["reported_records"],7)
        self.assertEqual(attr["waves"][1]["later_entrants"],["b"])
        self.assertEqual(attr["waves"][2]["later_entrants"],["c"])
        self.assertEqual(attr["waves"][2]["returned"],[{"id":"a","previous_observed_wave":"baseline","gap":[{"wave":"followup","state":"eligible_missing"}]}])
        p=rep["group_lock"]["result"]
        assignments={x["record_id"]:x["partition"] for x in p["assignments"]}
        self.assertEqual(assignments["a"],assignments["b"])
        self.assertEqual(assignments["u"],assignments["z"])
        self.assertEqual(sum(x["record_count"] for x in p["partitions"]),5)
        self.assertEqual(sum(x["group_count"] for x in p["partitions"]),3)
        self.assertTrue(all(rep["conservation"].values()))
        for r in [*(x["receipt"] for x in rep["survey_by_wave"]),rep["attrition"],rep["group_lock"],rep["projection_receipt"]]:
            self.assertEqual(r["result_sha256"],digest(r["result"]))
            self.assertIn("input_sha256",r)

    def test_component_inputs_are_exact(self):
        spec=req()
        rep=workflow.run(FILE.read_bytes())
        observations=spec["observations"]
        known=[]
        for w in spec["waves"]:
            rows=sorted((r for r in observations if r["wave"]==w),key=lambda x:x["id"])
            surveyed=[{k:v for k,v in r.items() if k!="wave"} for r in rows]
            stage=next(x["receipt"] for x in rep["survey_by_wave"] if x["wave"]==w)
            self.assertEqual(stage["input_sha256"],digest({"records":surveyed}))
            for row in rows:
                if row["eligibility"]!="unknown":
                    eligible=row["eligibility"]=="eligible"
                    known.append({"id":row["id"],"wave":w,"eligible":eligible,
                                  "observed":eligible and row["response_status"] in ("partial","complete")})
        self.assertEqual(rep["attrition"]["input_sha256"],digest({"waves":spec["waves"],"records":known}))
        self.assertEqual(rep["projection"]["known_records_projected_sha256"],digest(known))
        roster=sorted(spec["roster"],key=lambda x:x["record_id"])
        self.assertEqual(rep["group_lock"]["input_sha256"],digest({
            "records":roster,"salt":spec["salt"],"partitions":spec["partitions"]}))
        projection_input={"waves":spec["waves"],"roster":roster,
            "observations":[r for w in spec["waves"] for r in sorted(
            (x for x in observations if x["wave"]==w),key=lambda x:x["id"])]}
        self.assertEqual(rep["projection_receipt"]["input_sha256"],digest(projection_input))

    def test_projection_unknown_vs_no_row(self):
        rep=workflow.run(FILE.read_bytes())
        for w in rep["projection"]["waves"]:
            self.assertEqual(sum(w["state_counts"].values()),5)
        self.assertEqual(rep["projection"]["waves"][0]["unknown_eligibility_ids"],["u"])
        self.assertEqual(rep["projection"]["waves"][0]["no_row_ids"],["z"])
        self.assertEqual(rep["projection"]["waves"][1]["unknown_eligibility_ids"],["c"])
        self.assertEqual(rep["projection"]["waves"][1]["known_eligible_excluded_ids"],["a"])
        self.assertEqual(rep["projection"]["waves"][1]["no_row_ids"],["u","z"])
        self.assertEqual(rep["projection"]["waves"][0]["eligible_missing_no_response_ids"],["b"])

    def test_group_lock_independent_of_observation_order(self):
        initial=req()
        a=workflow.run(json.dumps(initial).encode())
        initial["observations"]=list(reversed(initial["observations"]))
        initial["roster"]=list(reversed(initial["roster"]))
        b=workflow.run(json.dumps(initial).encode())
        self.assertEqual(a["group_lock"]["result"],b["group_lock"]["result"])
        self.assertEqual(a["attrition"]["result"],b["attrition"]["result"])
        self.assertEqual(a["projection"],b["projection"])

    def test_unknown_only_and_empty(self):
        p=req(); p["observations"]=[]; p["roster"]=[]
        x=workflow.run(json.dumps(p).encode())
        self.assertEqual(x["projection"]["counts"]["roster"],0)
        self.assertEqual(x["attrition"]["result"]["counts"]["ids"],0)
        self.assertTrue(all(x["conservation"].values()))
        p=req(); p["observations"]=[z for z in p["observations"] if z["eligibility"]=="unknown"]
        x=workflow.run(json.dumps(p).encode())
        self.assertEqual(x["projection"]["counts"]["projected_known"],0)
        self.assertEqual(x["projection"]["roster_without_known_records"],["a","b","c","u","z"])

    def test_reject_invalid(self):
        bad=[]
        for key,value in [("waves",["x","x"]),("waves",[]),("salt",""),("partitions",[]),("roster",{}),("observations",{})]:
            x=req();x[key]=value;bad.append(json.dumps(x).encode())
        for target,k,v in [("roster","record_id",""),("roster","group_id",""),
                           ("observations","id","not_roster"),("observations","wave","future"),
                           ("observations","eligibility","maybe"),("observations","invited",1),
                           ("observations","invited",False),("observations","response_status","unknown"),
                           ("partitions","weight",True),("partitions","weight",0)]:
            x=req();x[target][0][k]=v;bad.append(json.dumps(x).encode())
        x=req(); x["observations"].append(x["observations"][0]);bad.append(json.dumps(x).encode())
        x=req();x["roster"].append(x["roster"][0]);bad.append(json.dumps(x).encode())
        x=req();x["partitions"].append(x["partitions"][0]);bad.append(json.dumps(x).encode())
        x=req();x["observations"][0]["response_status"]="excluded";bad.append(json.dumps(x).encode())
        bad += [b'{"waves":[],"waves":[]}',b'\xff',b'{"waves":NaN}',b' '*(workflow.MAX_BYTES+1)]
        for raw in bad:
            with self.subTest(raw=raw[:60]):
                cp=cli(raw)
                self.assertEqual((cp.returncode,cp.stdout),(2,b""))
                self.assertEqual(json.loads(cp.stderr)["error"]["code"],"INVALID_INPUT")

if __name__=="__main__":
    unittest.main()
