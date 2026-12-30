import unittest
from workflow import run_workflow
from pocket_executor import Executor
STEPS=[{"id":"a","route":"math.summary","arguments":{"values":[1,3]}},{"id":"b","route":"math.summary","arguments":{"values":[4,8]}}]
AVAILABLE={"name":"mean","step":"a","path":"/mean"}
MISSING={"name":"missing","step":"a","path":"/unlisted"}
PENDING={"name":"later","step":"b","path":"/mean"}
class Completion(unittest.TestCase):
 def run_case(self,outputs,status,counts,controls=None,workflow=None):
  e=Executor(lambda *_:self.fail("network forbidden"));r=run_workflow(e,STEPS,"execute",{"outputs":outputs,**(controls or {})})
  self.assertEqual(r["status"],workflow or "WORKFLOW_EXECUTED")
  self.assertEqual(r["output_status"],status);self.assertEqual(r["output_summary"],counts)
  return r
 def test_complete(self):self.run_case([AVAILABLE],"OUTPUTS_COMPLETE",{"total":1,"available":1,"pending":0,"unavailable":0})
 def test_partial(self):self.run_case([AVAILABLE,MISSING],"OUTPUTS_PARTIAL",{"total":2,"available":1,"pending":0,"unavailable":1})
 def test_unavailable(self):self.run_case([MISSING],"OUTPUTS_UNAVAILABLE",{"total":1,"available":0,"pending":0,"unavailable":1})
 def test_pending(self):
  r=self.run_case([AVAILABLE,PENDING],"OUTPUTS_PENDING",{"total":2,"available":1,"pending":1,"unavailable":0},{"max_new_steps":1},"WORKFLOW_PAUSED")
  self.assertIn("checkpoint",r)
 def test_plain_workflow_unchanged(self):
  r=run_workflow(Executor(),STEPS,"execute")
  self.assertNotIn("output_status",r);self.assertNotIn("output_summary",r)
if __name__=="__main__":unittest.main()
