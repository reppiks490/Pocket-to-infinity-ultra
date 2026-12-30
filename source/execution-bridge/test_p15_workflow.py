import copy,unittest
from pocket_executor import Executor
from workflow import run_workflow

STEPS=[
 {"id":"means","route":"math.summary","arguments":{"values":[2,4,6]}},
 {"id":"text","route":"text.metrics","arguments":{"text":"hello world"}},
 {"id":"combined","route":"math.quantile","arguments":{"values":[{"$ref":"means","path":"/mean"},{"$ref":"text","path":"/words"}],"q":0.5}},
 {"id":"hash","route":"math.sha256","arguments":{"text":"done"},"when":{"$ref":"text","path":"/words","equals":2}},
 {"id":"other","route":"math.sha256","arguments":{"text":"not used"},"when":{"$ref":"text","path":"/words","equals":3}},
 {"id":"skip","route":"text.metrics","arguments":{"text":{"$ref":"other","path":"/sha256"}}}
]
class P15(unittest.TestCase):
 def setUp(self): self.calls=[];self.e=Executor(lambda *a:self.calls.append(a))
 def test_levels_plan_no_call(self):
  r=run_workflow(self.e,STEPS,"plan")
  self.assertEqual(r["status"],"WORKFLOW_PLANNED");self.assertEqual(r["levels"],[["means","text"],["combined","hash","other"],["skip"]]);self.assertEqual(self.calls,[])
 def test_branch(self):
  r=run_workflow(self.e,STEPS,"execute")
  self.assertEqual(r["status"],"WORKFLOW_EXECUTED")
  d={x["id"]:x["receipt"] for x in r["steps"]}
  self.assertEqual(d["combined"]["result"]["quantile"],3)
  self.assertEqual(d["hash"]["status"],"EXECUTED");self.assertEqual(d["other"]["status"],"BRANCH_SKIPPED");self.assertEqual(d["skip"]["status"],"DEPENDENCY_SKIPPED")
 def test_failed_prefix_no_resume_token(self):
  steps=[{"id":"first","route":"math.summary","arguments":{"values":[1,2]}},{"id":"bad","route":"math.sha256","arguments":{"text":{"$ref":"first","path":"/missing"}}},{"id":"pending","route":"math.sha256","arguments":{"text":{"$ref":"bad","path":"/sha256"}}}]
  r=run_workflow(self.e,steps,"execute",{"max_new_steps":2})
  self.assertEqual(r["status"],"WORKFLOW_PARTIAL");self.assertNotIn("checkpoint",r);self.assertEqual(r["steps"][1]["receipt"]["status"],"REFERENCE_FAILED");self.assertEqual(r["pending"],["pending"])
 def test_pause_resume(self):
  p=run_workflow(self.e,STEPS,"execute",{"max_new_steps":2})
  self.assertEqual(p["status"],"WORKFLOW_PAUSED");self.assertEqual(len(p["steps"]),2)
  self.assertEqual(p["pending"],["combined","hash","other","skip"])
  q=run_workflow(self.e,STEPS,"execute",{"max_new_steps":2,"checkpoint":p["checkpoint"]})
  self.assertEqual(q["status"],"WORKFLOW_PAUSED");self.assertEqual(q["replayed_steps"],2)
  r=run_workflow(self.e,STEPS,"execute",{"checkpoint":q["checkpoint"]})
  self.assertEqual(r["status"],"WORKFLOW_EXECUTED");self.assertEqual(r["replayed_steps"],4)
  got={v["id"]:v["receipt"] for v in r["steps"]};self.assertEqual(got["combined"]["result"]["quantile"],3)
  self.assertEqual(self.calls,[])
 def test_tampered_checkpoint(self):
  p=run_workflow(self.e,STEPS,"execute",{"max_new_steps":2})
  c=copy.deepcopy(p["checkpoint"]);c["completed"][0]["result_sha256"]="f"*64
  self.assertEqual(run_workflow(self.e,STEPS,"execute",{"checkpoint":c})["status"],"REFUSED")
  c=copy.deepcopy(p["checkpoint"]);c["completed"][0]["id"]="bogus"
  self.assertEqual(run_workflow(self.e,STEPS,"execute",{"checkpoint":c})["status"],"REFUSED")
 def test_external_checkpoint_rejected_and_cancel_no_calls(self):
  s=[{"id":"g","route":"github.repository","arguments":{"repo":"pallets/flask"}}]
  self.assertEqual(run_workflow(self.e,s,"execute",{"max_new_steps":1})["status"],"REFUSED")
  self.assertEqual(run_workflow(self.e,s,"execute",{"cancel":True})["status"],"WORKFLOW_CANCELLED")
  self.assertEqual(self.calls,[])
 def test_branch_external_denied(self):
  s=[STEPS[1],{"id":"bad","route":"github.repository","arguments":{"repo":"pallets/flask"},"when":{"$ref":"text","path":"/words","equals":2}}]
  self.assertEqual(run_workflow(self.e,s,"execute")["status"],"REFUSED");self.assertEqual(self.calls,[])
 def test_invalid_pointer_escape_preflight(self):
  s=[{"id":"g","route":"github.repository","arguments":{"repo":"pallets/flask"}},{"id":"bad","route":"text.metrics","arguments":{"text":{"$ref":"g","path":"/foo~2"}}}]
  self.assertEqual(run_workflow(self.e,s,"execute")["status"],"REFUSED");self.assertEqual(self.calls,[])
 def test_no_duplicate_fault_retries(self):
  s=[{"id":"g","route":"github.repository","arguments":{"repo":"pallets/flask"}},{"id":"d","route":"text.metrics","arguments":{"text":{"$ref":"g","path":"/description"}}}]
  r=run_workflow(self.e,s,"execute")
  self.assertEqual(r["status"],"WORKFLOW_PARTIAL");self.assertEqual(len(self.calls),1)
 def test_rehashed_prefix_rejected_after_replay(self):
  from pocket_executor import digest
  p=run_workflow(self.e,STEPS,"execute",{"max_new_steps":2})
  c=copy.deepcopy(p["checkpoint"]);c["completed"][0]["result_sha256"]="f"*64
  c["checkpoint_sha256"]=digest({k:v for k,v in c.items() if k!="checkpoint_sha256"})
  r=run_workflow(self.e,STEPS,"execute",{"checkpoint":c})
  self.assertEqual(r["status"],"REFUSED");self.assertTrue(r["attempted"]);self.assertEqual(self.calls,[])
 def test_dynamic_local_binding_not_checkpoint_trusted(self):
  from pocket_executor import Route
  e=Executor(approved_bindings={"example.dynamic":Route("fixture","test","local_compute",lambda a,http:self.calls.append(a),lambda a:a)})
  self.assertEqual(run_workflow(e,[{"id":"x","route":"example.dynamic","arguments":{}}],"execute",{"max_new_steps":1})["status"],"REFUSED")
  self.assertEqual(self.calls,[])
 def test_real_stdio_pause_resume(self):
  import json,subprocess,sys
  with subprocess.Popen([sys.executable,"mcp_stdio.py"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
   def send(i,a):
    p.stdin.write(json.dumps({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":"pocket_execute","arguments":a}})+"\n");p.stdin.flush()
    return json.loads(json.loads(p.stdout.readline())["result"]["content"][0]["text"])
   r=send(1,{"steps":STEPS,"mode":"execute","controls":{"max_new_steps":2}})
   self.assertEqual(r["status"],"WORKFLOW_PAUSED")
   v=send(2,{"steps":STEPS,"mode":"execute","controls":{"checkpoint":r["checkpoint"]}})
   self.assertEqual(v["status"],"WORKFLOW_EXECUTED");self.assertEqual(v["replayed_steps"],2)
   p.stdin.close();p.wait(timeout=5)
