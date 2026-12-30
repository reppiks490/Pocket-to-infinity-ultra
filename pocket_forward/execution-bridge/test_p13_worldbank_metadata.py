"""Ordinary local source completeness controls, no public requests."""
import unittest,json
from pathlib import Path
from unittest.mock import patch
from pocket_executor import Executor,ProviderError,digest
import universe_rest as rest
CASES=json.loads(Path(__file__).with_name('p13-worldbank-metadata-cases.json').read_text())
class WorldBankMetadata(unittest.TestCase):
 def test_receipts(self):
  for c in CASES:
   with self.subTest(c['label']):
    calls=[];real=rest.execute
    def fake(route,args,fetch=None):
     return real(route,args,lambda url,accept:calls.append(url) or c['body'])
    with patch.object(rest,'execute',fake):
     e=Executor(lambda *a:self.fail('Unexpected network'))
     plan=e.run(c['route'],c['args'],'plan');self.assertEqual(plan['status'],'READY_TO_TEST');self.assertEqual(calls,[])
     z=e.run(c['route'],c['args'],'execute')
     self.assertEqual(len(calls),1);self.assertTrue(z['attempted'])
     self.assertEqual(z['status'],'EXECUTED' if c['good'] else 'PROVIDER_FAILED',z)
     if c['good']:
      self.assertEqual(z['result_sha256'],digest(z['result']));self.assertEqual(z['result']['records'],c['expected'])
     else:self.assertNotIn('result',z);self.assertNotIn('result_sha256',z)
if __name__=='__main__':unittest.main()
