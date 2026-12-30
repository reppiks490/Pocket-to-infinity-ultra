import unittest,tempfile,copy
from pathlib import Path
from pocket_executor import Executor,Refused,digest
from workflow import run_workflow
from evidence_manifest import EvidenceLedger,runtime_identity,project,validate_projection,replay_step_result
STEPS=[
 {"id":"a","route":"math.summary","arguments":{"values":[1,3,5]}},
 {"id":"bad","route":"math.quantile","arguments":{"values":[1,2],"q":{"$ref":"a","path":"/count"}}},
 {"id":"ok","route":"math.summary","arguments":{"values":[4,8]}}]
class StepIdentity(unittest.TestCase):
 def raw(self):return run_workflow(Executor(lambda *a:self.fail("unexpected network")),STEPS,"execute")
 def test_actual_partial_export(self):
  raw=self.raw();self.assertEqual(raw["status"],"WORKFLOW_PARTIAL")
  with tempfile.TemporaryDirectory() as t:
   l=EvidenceLedger(Path(t)/"ledger.json",runtime_identity(Path(__file__).parent));h=l.append(raw,"runtime");m=l.export(h)
   r=m["entries"][0]["receipt"];original={s["id"]:s["receipt"] for s in raw["steps"]}
   for row in r["steps"]:
    x=original[row["id"]]
    for k in ("request_id","started_at","finished_at","duration_ms","input_sha256"):
     if k in x:self.assertEqual(row[k],x[k])
   out=replay_step_result(m,h,raw["request_id"],"ok",original["ok"]["result"])
   self.assertTrue(out["hash_matches"]);self.assertEqual(out["coverage"],"PARTIAL_WORKFLOW")
   self.assertFalse(out["authenticity_proven"])
 def test_ordinary_invalid_metadata(self):
  for key,value in (("finished_at","2000-01-01T00:00:00Z"),("duration_ms",-1),("input_sha256","missing")):
   raw=self.raw();raw["steps"][0]["receipt"][key]=value;raw["result_sha256"]=digest(raw["steps"])
   with self.subTest(key=key),self.assertRaises(Refused):project(raw,"runtime")
 def test_legacy_projection_still_valid(self):
  r=project(self.raw(),"runtime")
  for s in r["steps"]:
   for k in ("request_id","started_at","finished_at","duration_ms","input_sha256"):s.pop(k,None)
  validate_projection(r)
if __name__=="__main__":unittest.main()
