import json,sys,tempfile,unittest
from pathlib import Path
from runtime_config import Runtime
from pocket_executor import ProviderError,Refused,digest
SCHEMA={'type':'object','properties':{},'additionalProperties':False}
class T:
 def __init__(self,ident,events,fail_close=0,fail_init=False): self.ident=ident;self.events=events;self.fail_close=fail_close;self.fail_init=fail_init;self.posts=0;self.closes=0
 def post(self,r,h):
  self.posts+=1;method=r['method']
  if method=='initialize' and self.fail_init:raise ProviderError('starting fixture failed')
  if method=='notifications/initialized':return 202,{},''
  result={'protocolVersion':'2025-11-25','capabilities':{'tools':{}}} if method=='initialize' else {'tools':[{'name':'sample','inputSchema':SCHEMA}]} if method=='tools/list' else {'content':[{'type':'text','text':'ok'}]}
  return 200,{'Content-Type':'application/json'},json.dumps({'jsonrpc':'2.0','id':r['id'],'result':result})
 def close(self):
  self.closes+=1;self.events.append(self.ident)
  if self.fail_close>0:self.fail_close-=1;raise OSError('fixture secret should not surface')
def provider(ident,granted=True):return {'id':ident,'transport':'https','endpoint':'https://example.invalid/mcp','grants':[{'route':ident+'.sample','tool_name':'sample','schema_sha256':digest(SCHEMA),'free_read_only_verified':True}] if granted else []}
class ShutdownTests(unittest.TestCase):
 def test_close_all_retries_only_failed_and_revokes_routes(self):
  events=[];a=T('first',events);b=T('second',events,fail_close=1);c=T('third',events)
  rt=Runtime({'providers':[provider('first'),provider('second'),provider('third')]},transport_factory=lambda p:{'first':a,'second':b,'third':c}[p['id']])
  with self.assertRaisesRegex(ProviderError,'cleanup pending'):rt.close()
  self.assertEqual(events,['third','second','first']);self.assertEqual(rt.cleanup_pending,['second']);post_count=sum(t.posts for t in [a,b,c]);
  for ident in ['first','second','third']:self.assertEqual(rt.executor.run(ident+'.sample',{},'execute')['status'],'REFUSED')
  self.assertEqual(sum(t.posts for t in [a,b,c]),post_count)
  rt.close();rt.close();self.assertEqual(events,['third','second','first','second']);self.assertEqual(rt.cleanup_pending,[])
 def test_startup_primary_error_not_masked_and_cleanup_continues(self):
  events=[];a=T('first',events);b=T('second',events,fail_close=9)
  bad=provider('second');bad['grants'][0]['schema_sha256']='bad'
  with self.assertRaisesRegex(Refused,'missing or changed upstream schema') as exc:
   Runtime({'providers':[provider('first'),bad]},transport_factory=lambda p:{'first':a,'second':b}[p['id']])
  self.assertIn('second',' '.join(getattr(exc.exception,'__notes__',[])));self.assertNotIn('fixture secret',' '.join(getattr(exc.exception,'__notes__',[])));self.assertEqual(events,['second','first','second'])
 def test_partial_mode_preserves_healthy_with_cleanup_pending(self):
  events=[];a=T('broken',events,fail_close=4,fail_init=True);b=T('healthy',events)
  rt=Runtime({'providers':[provider('broken'),provider('healthy')],'allow_partial_providers':True},transport_factory=lambda p:{'broken':a,'healthy':b}[p['id']]);
  self.assertEqual(rt.provider_status['broken'],'UNAVAILABLE_CLEANUP_PENDING');self.assertEqual(rt.provider_status['healthy'],'BOUND');self.assertEqual(rt.executor.run('broken.sample',{},'execute')['status'],'UNBOUND');self.assertEqual(rt.executor.run('healthy.sample',{},'execute')['status'],'EXECUTED');
  with self.assertRaises(ProviderError):rt.close()
  self.assertEqual(b.closes,1);self.assertEqual(rt.cleanup_pending,['broken']);rt.close();self.assertEqual(b.closes,1);self.assertEqual(rt.cleanup_pending,[])
 def test_real_child_reaped_even_when_another_close_fails(self):
  from mcp_stdio_client import StdioTransport
  from pocket_public_provider import SCHEMAS
  root=Path(__file__).resolve().parent
  real=StdioTransport([sys.executable,str(root/'pocket_public_provider.py')],str(root),timeout_s=5)
  events=[];broken=T('broken',events,fail_close=1)
  p={'id':'real','transport':'stdio','argv':[sys.executable,str(root/'pocket_public_provider.py')],'cwd':str(root),'grants':[{'route':'real.math_summary','tool_name':'math_summary','schema_sha256':digest(SCHEMAS['math_summary'][1]),'free_read_only_verified':True}]}
  rt=Runtime({'providers':[p,provider('broken')]},allow_local_exec=True,transport_factory=lambda p:real if p['id']=='real' else broken)
  try:
   self.assertEqual(rt.executor.run('real.math_summary',{'values':[2,4]},'execute')['status'],'EXECUTED')
   with self.assertRaises(ProviderError):rt.close()
   self.assertIsNotNone(real.process.poll());self.assertFalse(real.reader.is_alive());self.assertEqual(rt.cleanup_pending,['broken']);rt.close()
   self.assertEqual(rt.executor.run('real.math_summary',{'values':[2,4]},'execute')['status'],'REFUSED');self.assertEqual(rt.executor.run('math.summary',{'values':[1,3]},'execute')['result']['mean'],2)
  finally:real.close()
 def test_concurrent_close_is_idempotent(self):
  from concurrent.futures import ThreadPoolExecutor
  import time
  class Slow(T):
   def close(self):time.sleep(.05);super().close()
  events=[];t=Slow('first',events);rt=Runtime({'providers':[provider('first')]},transport_factory=lambda _:t)
  with ThreadPoolExecutor(2) as ex:list(ex.map(lambda _:rt.close(),range(2)))
  self.assertEqual(events,['first']);self.assertEqual(rt.cleanup_pending,[])
if __name__=='__main__':unittest.main()
