import unittest,sys,json
from pathlib import Path
from runtime_config import Runtime
from mcp_stdio_client import StdioTransport
from pocket_executor import Refused,digest
from pocket_public_provider import SCHEMAS
ROOT=Path(__file__).resolve().parent
def healthy():
 return {'id':'healthy','transport':'stdio','argv':[sys.executable,str(ROOT/'pocket_public_provider.py')],'cwd':str(ROOT),'grants':[{'route':'healthy.math_summary','tool_name':'math_summary','schema_sha256':digest(SCHEMAS['math_summary'][1]),'free_read_only_verified':True}]}
def broken():
 return {'id':'broken','transport':'https','endpoint':'https://example.invalid/mcp','grants':[{'route':'broken.sample','tool_name':'sample','schema_sha256':'0'*64,'free_read_only_verified':True}]}
class Faulty:
 def __init__(self,method,error=OSError):self.method=method;self.error=error;self.posts=[];self.closed=0
 def post(self,req,headers):
  self.posts.append(req['method'])
  if req['method']==self.method:raise self.error('controlled transport error')
  if req['method']=='notifications/initialized':return 202,{},''
  result={'protocolVersion':'2025-11-25','capabilities':{'tools':{}}}
  return 200,{'Content-Type':'application/json'},json.dumps({'jsonrpc':'2.0','id':req['id'],'result':result})
 def close(self):self.closed+=1
class PartialIOTests(unittest.TestCase):
 def test_oserror_during_initialize_or_discovery_preserves_real_provider(self):
  for phase in ('initialize','tools/list'):
   with self.subTest(phase=phase):
    fault=Faulty(phase);created=[]
    def factory(p):
     if p['id']=='broken':return fault
     t=StdioTransport(p['argv'],p['cwd'],timeout_s=5);created.append(t);return t
    try:
     rt=Runtime({'providers':[healthy(),broken()],'allow_partial_providers':True},allow_local_exec=True,transport_factory=factory)
     try:
      self.assertEqual(rt.provider_status['broken'],'UNAVAILABLE');self.assertEqual(rt.provider_status['healthy'],'BOUND')
      self.assertEqual(rt.executor.run('broken.sample',{},'execute')['status'],'UNBOUND')
      self.assertEqual(fault.posts.count(phase),1)
      self.assertEqual(rt.executor.run('healthy.math_summary',{'values':[4,8]},'execute')['result']['structuredContent']['result']['mean'],6)
     finally:rt.close()
     self.assertIsNotNone(created[0].process.poll());self.assertFalse(created[0].reader.is_alive())
     self.assertEqual(fault.posts.count(phase),1)
    finally:
     for t in created:t.close()
 def test_strict_and_refused_fail_closed(self):
  for error,partial in [(OSError,False),(Refused,True)]:
   with self.subTest(error=error.__name__,partial=partial):
    fault=Faulty('initialize',error)
    with self.assertRaises(error):Runtime({'providers':[broken()],'allow_partial_providers':partial},transport_factory=lambda _:fault)
    self.assertEqual(fault.posts,['initialize']);self.assertGreaterEqual(fault.closed,1)
if __name__=='__main__':unittest.main()
