import unittest,json,sys
from pathlib import Path
from mcp_http import MCPClient
from mcp_stdio_client import StdioTransport
from pocket_executor import ProviderError,Refused
class BadReply:
 def __init__(self,bad):self.bad=bad;self.calls=[];self.closed=0
 def post(self,r,h):
  self.calls.append(r['method']);m=r['method']
  if m=='notifications/initialized':return 202,{},''
  if m=='tools/list':return self.bad
  return 200,{'Content-Type':'application/json','Mcp-Session-Id':'fixture-session'},json.dumps({'jsonrpc':'2.0','id':r['id'],'result':{'protocolVersion':'2025-11-25','capabilities':{'tools':{}}}})
 def close(self):self.closed+=1
class TransportContractTests(unittest.TestCase):
 def test_malformed_return_invalidates_session_no_further_dispatch(self):
  for bad in (None,(200,{}),(200,{},'',None),{'status':200},(True,{},'')):
   with self.subTest(bad=bad):
    t=BadReply(bad);c=MCPClient(t);c.initialize()
    with self.assertRaises(ProviderError):c.list_tools()
    self.assertIsNone(c.version);self.assertIsNone(c.session);self.assertGreaterEqual(t.closed,1)
    before=list(t.calls)
    with self.assertRaises(Refused):c.list_tools()
    self.assertEqual(t.calls,before)
 def test_actual_healthy_local_provider_is_unaffected(self):
  root=Path(__file__).resolve().parent
  t=StdioTransport([sys.executable,str(root/'pocket_public_provider.py')],str(root),timeout_s=5);c=MCPClient(t)
  try:
   c.initialize();self.assertTrue(any(x['name']=='math_summary' for x in c.list_tools()))
   self.assertEqual(c.call_tool('math_summary',{'values':[2,4,6]})['structuredContent']['result']['mean'],4)
  finally:t.close()
  self.assertIsNotNone(t.process.poll())
if __name__=='__main__':unittest.main()
