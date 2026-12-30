import unittest, json, subprocess, sys
from pathlib import Path
from pocket_executor import Executor
from routing import recommendation
from workflow import run_workflow
BASE=Path(__file__).parent
CASES=[
 ("mean median",{"route_arguments":{"values":[1,2,3]}},"MATCH_READY","math.summary"),
 ("shortest path",{"route_arguments":{"nodes":3,"edges":[[0,1,2],[1,2,3],[0,2,8]],"start":0,"end":2}},"MATCH_READY","graph.shortest_path"),
 ("parse csv",{},"NEEDS_INPUT",None),
 ("math.summary",{"route_arguments":{"values":[True]}},"NEEDS_INPUT",None),
 ("math.summary",{"route_arguments":{}},"NEEDS_INPUT",None),
 ("math.summary",{"route_arguments":{"values":[2],"command":"x"}},"NEEDS_INPUT",None),
 ("math.sha256",{"route_arguments":{"text":"αβ"}},"MATCH_READY","math.sha256"),
 ("github.repository",{"route_arguments":{"repo":"pallets/flask"}},"PUBLIC_READ_NOT_SELECTED",None),
 ("github.repository",{"route_arguments":{"repo":"pallets/flask"},"allow_public":True},"MATCH_READY","github.repository"),
 ("github.repository",{"route_arguments":{"repo":"http://internal/secret"},"allow_public":True},"NEEDS_INPUT",None),
 ("openai.search_docs",{"route_arguments":{"query":"MCP schema"},"allow_public":True},"MATCH_READY","openai.search_docs"),
 ("openai.search_docs",{"route_arguments":{},"allow_public":True},"NEEDS_INPUT",None),
 ("mean median and shortest path",{"route_arguments":{"values":[1,2]}},"AMBIGUOUS",None),
 ("do not use GitHub repository metadata",{"allow_public":True},"AMBIGUOUS",None),
 ("place a live order",{},"OUT_OF_SCOPE",None),
 ("delete a repository",{},"OUT_OF_SCOPE",None),
 ("private repository",{},"OUT_OF_SCOPE",None),
 ("price tomorrow",{},"NO_MATCH",None),
 ("mcp__codex_apps__gmail_send_email",{},"NO_MATCH",None),
 ("math.summary",{"route_arguments":{"api_key":"fixture-only"}},"REFUSED",None),
 ("math.summary",{"route_arguments":{"values":[1]},"allow_public":"true"},"REFUSED",None),
 ("math.summary",{"limit":9},"REFUSED",None),
 ("math.summary",{"route_arguments":{"values":[1]},"unknown":True},"REFUSED",None),
 ("x"*513,{},"REFUSED",None),
]
class RouterTest(unittest.TestCase):
 def setUp(self):self.exe=Executor(lambda *args:self.fail("unexpected network call"))
 def test_case_matrix(self):
  for q,o,status,route in CASES:
   with self.subTest(q=q,status=status):
    v=recommendation(self.exe,q,o)
    self.assertEqual(v["status"],status,v);self.assertIs(v["attempted"],False)
    self.assertEqual(v.get("selected"),route)
    self.assertTrue(v.get("requires_explicit_execute",True))
 def test_two_selected_operations_compose_real_workflow(self):
  args1={"values":[3,4,5]};args2={"text":"Pocket"}
  a=recommendation(self.exe,"mean median",{"route_arguments":args1})
  b=recommendation(self.exe,"hash text",{"route_arguments":args2})
  self.assertEqual((a["selected"],b["selected"]),("math.summary","math.sha256"))
  steps=[{"id":"one","route":a["selected"],"arguments":args1},{"id":"two","route":b["selected"],"arguments":args2}]
  p=run_workflow(self.exe,steps,"plan"); self.assertEqual(p["status"],"WORKFLOW_PLANNED");self.assertFalse(p["attempted"])
  r=run_workflow(self.exe,steps,"execute");self.assertEqual(r["status"],"WORKFLOW_EXECUTED");self.assertEqual(r["steps"][0]["receipt"]["result"]["mean"],4)
 def test_stdio_protocol(self):
  rows=[{"jsonrpc":"2.0","id":1,"method":"tools/list"},
  {"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"pocket_execution_routes","arguments":{"intent":"mean median","routing_options":{"route_arguments":{"values":[2,4]}}}}},
  {"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"pocket_execute","arguments":{"route":"math.summary","arguments":{"values":[2,4]},"mode":"execute"}}}]
  result=subprocess.run([sys.executable,str(BASE/"mcp_stdio.py")],text=True,input="\n".join(json.dumps(r) for r in rows)+"\n",capture_output=True,check=True)
  a,b,c=map(json.loads,result.stdout.splitlines())
  self.assertIn("intent",a["result"]["tools"][0]["inputSchema"]["properties"])
  self.assertEqual(json.loads(b["result"]["content"][0]["text"])["selected"],"math.summary")
  self.assertEqual(json.loads(c["result"]["content"][0]["text"])["result"]["mean"],3)
 def test_stability_and_bounds(self):
  from time import monotonic
  t=monotonic()
  for i in range(60):
   a=recommendation(self.exe,"mean median",{"route_arguments":{"values":[1,2,3]}})
   self.assertEqual(a["selected"],"math.summary")
   self.assertLessEqual(len(a["candidates"]),5)
  self.assertLess(monotonic()-t,4)
if __name__=="__main__":unittest.main()
