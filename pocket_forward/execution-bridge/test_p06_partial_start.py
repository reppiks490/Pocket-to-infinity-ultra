import unittest,sys
from pathlib import Path
from runtime_config import Runtime
from mcp_stdio_client import StdioTransport
from pocket_executor import ProviderError,Refused,digest
from pocket_public_provider import SCHEMAS
ROOT=Path(__file__).resolve().parent
def healthy():
 return {'id':'healthy','transport':'stdio','argv':[sys.executable,str(ROOT/'pocket_public_provider.py')],'cwd':str(ROOT),'grants':[{'route':'healthy.math_summary','tool_name':'math_summary','schema_sha256':digest(SCHEMAS['math_summary'][1]),'free_read_only_verified':True}]}
BROKEN={'id':'broken','transport':'https','endpoint':'https://example.invalid/mcp','grants':[{'route':'broken.sample','tool_name':'sample','schema_sha256':'0'*64,'free_read_only_verified':True}]}
class PartialStartTests(unittest.TestCase):
 def test_provider_creation_failure_partial_preserves_real_local_provider(self):
  for error in [ProviderError('fixture unavailable'),OSError('fixture unavailable')]:
   with self.subTest(error=type(error).__name__):
    calls=[];owned=[]
    def factory(p):
     calls.append(p['id'])
     if p['id']=='broken':raise error
     t=StdioTransport(p['argv'],p['cwd'],5);owned.append(t);return t
    try:
     rt=Runtime({'providers':[BROKEN,healthy()],'allow_partial_providers':True},allow_local_exec=True,transport_factory=factory)
     try:
      self.assertEqual(calls,['broken','healthy']);self.assertEqual(rt.provider_status['broken'],'UNAVAILABLE')
      self.assertEqual(rt.provider_status['healthy'],'BOUND')
      self.assertEqual(rt.executor.run('broken.sample',{},'execute')['status'],'UNBOUND')
      r=rt.executor.run('healthy.math_summary',{'values':[2,4,6]},'execute');self.assertEqual(r['status'],'EXECUTED');self.assertEqual(r['result']['structuredContent']['result']['mean'],4)
     finally:rt.close()
     self.assertIsNotNone(owned[0].process.poll());self.assertFalse(owned[0].reader.is_alive())
    finally:
     for t in owned:t.close()
 def test_strict_and_authorization_refusals_not_weakened(self):
  for err,partial in [(ProviderError('unavailable'),False),(OSError('unavailable'),False),(Refused('operator grant refused'),True)]:
   with self.subTest(err=type(err).__name__,partial=partial):
    calls=[]
    def factory(p):calls.append(p['id']);raise err
    with self.assertRaises(type(err)):
     Runtime({'providers':[BROKEN,healthy()],'allow_partial_providers':partial},allow_local_exec=True,transport_factory=factory)
    self.assertEqual(calls,['broken'])
if __name__=='__main__':unittest.main()
