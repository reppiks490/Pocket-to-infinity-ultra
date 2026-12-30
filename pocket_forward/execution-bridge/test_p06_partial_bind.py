import unittest,tempfile,sys,json
from pathlib import Path
from runtime_config import Runtime
from mcp_stdio_client import StdioTransport
from mcp_http import MCPClient
from pocket_executor import Refused,ProviderError,digest
from pocket_public_provider import SCHEMAS
ROOT=Path(__file__).resolve().parent
PROVIDER='''import sys,json
mode=sys.argv[1];schema=json.loads(sys.argv[2]);lists=0
for line in sys.stdin:
 q=json.loads(line);m=q["method"]
 if "id" not in q:continue
 r={"jsonrpc":"2.0","id":q["id"]}
 if m=="initialize":r["result"]={"protocolVersion":"2025-11-25","capabilities":{"tools":{}}}
 elif m=="tools/list":
  lists+=1
  if lists==2 and mode=="unavailable":r["error"]={"code":-32000,"message":"temporarily unavailable"}
  else:r["result"]={"tools":[{"name":"summary","inputSchema":{} if lists==2 and mode=="drift" else schema}]}
 print(json.dumps(r),flush=True)
'''
def healthy():
 return {'id':'healthy','transport':'stdio','argv':[sys.executable,str(ROOT/'pocket_public_provider.py')],'cwd':str(ROOT),'grants':[{'route':'healthy.summary','tool_name':'math_summary','schema_sha256':digest(SCHEMAS['math_summary'][1]),'free_read_only_verified':True}]}
class PartialBind(unittest.TestCase):
 def fixture(self,d,mode):
  p=Path(d)/'provider.py';p.write_text(PROVIDER);schema={'type':'object'}
  return {'id':'broken','transport':'stdio','argv':[sys.executable,str(p),mode,json.dumps(schema)],'cwd':d,'grants':[{'route':'broken.summary','tool_name':'summary','schema_sha256':digest(schema),'free_read_only_verified':True}]}
 def test_late_unavailable_does_not_erase_healthy_binding(self):
  with tempfile.TemporaryDirectory() as d:
   opened=[]
   def factory(p):
    t=StdioTransport(p['argv'],p['cwd'],5);opened.append(t);return t
   try:
    r=Runtime({'providers':[healthy(),self.fixture(d,'unavailable')],'allow_partial_providers':True},True,factory)
    try:
     self.assertEqual(r.provider_status,{'healthy':'BOUND','broken':'UNAVAILABLE'})
     self.assertNotIn('broken',r.clients)
     self.assertFalse(any(x['provider']=='broken' for x in r.proposals))
     self.assertEqual(r.executor.run('broken.summary',{},'execute')['status'],'UNBOUND')
     self.assertEqual(r.executor.run('healthy.summary',{'values':[2,4,6]},'execute')['result']['structuredContent']['result']['mean'],4)
     self.assertEqual(len(opened),2);self.assertIsNotNone(opened[1].process.poll())
    finally:r.close()
   finally:
    for t in opened:t.close()
 def test_actual_parent_stdio_remains_operational(self):
  with tempfile.TemporaryDirectory() as d:
   cfg=Path(d)/"runtime.json";cfg.write_text(json.dumps({"providers":[healthy(),self.fixture(d,"unavailable")],"allow_partial_providers":True}))
   t=StdioTransport([sys.executable,str(ROOT/"mcp_stdio.py"),"--config",str(cfg),"--allow-local-exec"],str(ROOT),8)
   c=MCPClient(t)
   try:
    c.initialize()
    r=c.call_tool("pocket_execute",{"route":"healthy.summary","arguments":{"values":[10,20]},"mode":"execute"})
    self.assertEqual(json.loads(r["content"][0]["text"])["result"]["structuredContent"]["result"]["mean"],15)
    with self.assertRaises(ProviderError):c.call_tool("pocket_execute",{"route":"broken.summary","arguments":{},"mode":"execute"})
    r=c.call_tool("pocket_execute",{"route":"healthy.summary","arguments":{"values":[2,4]},"mode":"execute"})
    self.assertEqual(json.loads(r["content"][0]["text"])["result"]["structuredContent"]["result"]["mean"],3)
   finally:t.close()
 def test_strict_and_schema_drift_still_refuse(self):
  for mode,partial,err in [('unavailable',False,ProviderError),('drift',True,Refused)]:
   with tempfile.TemporaryDirectory() as d:
    with self.assertRaises(err):Runtime({'providers':[healthy(),self.fixture(d,mode)],'allow_partial_providers':partial},True)
if __name__=='__main__':unittest.main()
