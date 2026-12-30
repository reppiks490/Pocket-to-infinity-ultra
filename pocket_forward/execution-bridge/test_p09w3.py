import json,unittest
from pathlib import Path
from pocket_executor import Executor
C=json.loads(Path(__file__).with_name('p09w3-cases.json').read_text())
class P09Wave3(unittest.TestCase):
 def test_oracle_cases(self):
  e=Executor(lambda *a:self.fail("Unexpected network"))
  for c in C['positive']:
   with self.subTest(route=c['route'],args=c['args']):
    z=e.run(c['route'],c['args'],'execute');self.assertEqual(z['status'],'EXECUTED',z);self.assertEqual(z['result'],c['expected'])
  for c in C['negative']:
   with self.subTest(route=c['route'],args=c['args']):
    z=e.run(c['route'],c['args'],'execute');self.assertEqual(z['status'],'REFUSED',z);self.assertFalse(z['attempted'])
 def test_roundtrip_hunks(self):
  e=Executor()
  for c in C['roundtrip']:
   h=e.run('dev.unified_hunk_parse',{'lines':c['lines']},'execute')['result']['hunks'];z=e.run('dev.patch_lines',{'source':c['source'],'hunks':h},'execute');self.assertEqual(z['status'],'EXECUTED',z);self.assertEqual(z['result']['lines'],c['modified'])
if __name__=='__main__':unittest.main()
