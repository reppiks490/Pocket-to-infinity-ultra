import json,sys,tempfile,unittest
from pathlib import Path
from mcp_http import MCPClient
from mcp_stdio_client import StdioTransport
from pocket_executor import ProviderError
FIXTURE='''import json,sys
mode=sys.argv[1]
for line in sys.stdin:
 q=json.loads(line);m=q["method"]
 if "id" not in q:continue
 if m=="initialize":result={"protocolVersion":"2025-11-25","capabilities":{"tools":{}}}
 elif m=="tools/list":result={"tools":[{"name":"summary","inputSchema":{"type":"object"}}]}
 else:
  method="notifications/message" if mode=="normal" else "notifications/tools/list_changed"
  print(json.dumps({"jsonrpc":"2.0","method":method,"params":{"level":"info","data":"working"}}),flush=True)
  if mode=="normal":
   print(json.dumps({"jsonrpc":"2.0","method":"notifications/progress","params":{"progressToken":"local","progress":1,"total":1}}),flush=True)
  result={"content":[{"type":"text","text":"mean=4"}],"structuredContent":{"mean":4}}
 print(json.dumps({"jsonrpc":"2.0","id":q["id"],"result":result}),flush=True)
'''
class Notices(unittest.TestCase):
 def run_fixture(self,mode):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);p=root/'provider.py';p.write_text(FIXTURE)
   t=StdioTransport([sys.executable,str(p),mode],str(root),timeout_s=5);c=MCPClient(t)
   try:
    c.initialize();self.assertEqual(c.list_tools()[0]["name"],"summary")
    if mode=="normal":
     for _ in range(2):self.assertEqual(c.call_tool("summary",{})["structuredContent"]["mean"],4)
     self.assertIsNotNone(c.version)
    else:
     with self.assertRaises(ProviderError):c.call_tool("summary",{})
     self.assertIsNone(c.version)
   finally:t.close()
   self.assertIsNotNone(t.process.poll())
 def test_ordinary_notices_do_not_break_two_real_calls(self):self.run_fixture("normal")
 def test_tool_change_is_not_ignored(self):self.run_fixture("changed")
if __name__=="__main__":unittest.main()
