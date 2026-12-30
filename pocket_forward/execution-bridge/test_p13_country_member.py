"""Exact ordinary source identity controls; no physical requests."""
import unittest,json
from pathlib import Path
from unittest.mock import patch
from pocket_executor import Executor,digest
import universe_rest as rest
CASES=json.loads(Path(__file__).with_name('p13-country-member-cases.json').read_text())
class CountryMember(unittest.TestCase):
 def test_receipts(self):
  failures=[]
  for c in CASES:
   with self.subTest(c['label']):
    calls=[];real=rest.execute
    def fake(route,args,fetch=None):return real(route,args,lambda u,a:calls.append(u) or c['body'])
    with patch.object(rest,'execute',fake):
     e=Executor(lambda *a:self.fail('unexpected physical request'))
     p=e.run(c['route'],c['args'],'plan');self.assertEqual(p['status'],'READY_TO_TEST');self.assertEqual(calls,[])
     r=e.run(c['route'],c['args'],'execute');self.assertEqual(len(calls),1);self.assertTrue(r['attempted'])
     self.assertEqual(r['status'],'EXECUTED' if c['good'] else 'PROVIDER_FAILED')
     if c['good']:self.assertEqual(r['result_sha256'],digest(r['result']));self.assertEqual(r['result']['records'],c['expected'])
     else:self.assertNotIn('result',r);self.assertNotIn('result_sha256',r)
if __name__=='__main__':unittest.main()
