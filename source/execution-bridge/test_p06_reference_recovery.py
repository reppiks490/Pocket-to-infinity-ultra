import unittest
from workflow import run_workflow
from pocket_executor import Executor
STEPS=[
 {"id":"summary","route":"math.summary","arguments":{"values":[1,3,5]}},
 {"id":"wrong","route":"math.sha256","arguments":{"text":{"$ref":"summary","path":"/unlisted"}}},
 {"id":"independent","route":"math.summary","arguments":{"values":[4,8]}},
 {"id":"blocked","route":"text.metrics","arguments":{"text":{"$ref":"wrong","path":"/sha256"}}}]
class Recovery(unittest.TestCase):
 def test_missing_reference_and_independent_branch(self):
  e=Executor(lambda *a: self.fail("unexpected network"))
  r=run_workflow(e,STEPS,"execute")
  self.assertEqual(r["status"],"WORKFLOW_PARTIAL")
  d={s["id"]:s["receipt"] for s in r["steps"]}
  self.assertEqual(d["wrong"]["status"],"REFERENCE_FAILED")
  self.assertEqual(d["wrong"]["reference"],{"source_step":"summary","path":"/unlisted"})
  self.assertFalse(d["wrong"]["attempted"])
  self.assertEqual(d["blocked"]["status"],"DEPENDENCY_FAILED")
  self.assertEqual(d["blocked"]["blocked_by"],["wrong"])
  self.assertEqual(d["independent"]["result"]["mean"],6)
  self.assertNotIn("checkpoint",r)
if __name__=="__main__":unittest.main()
