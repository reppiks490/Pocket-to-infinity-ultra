"""Independent exhaustive path and node-semver references."""
import json,pathlib,unittest
from pocket_executor import Executor
class DevWave7(unittest.TestCase):
 def test_oracles(self):
  d=json.loads((pathlib.Path(__file__).resolve().parents[1]/'p09w7-reference.json').read_text());e=Executor(lambda *x:self.fail('network'))
  for r,a,w in d['matrix']:
   with self.subTest(route=r):self.assertEqual(e.run(r,a,'execute')['result'],w)
  for r,a in d['neg']:
   with self.subTest(route=r):self.assertEqual(e.run(r,a,'execute')['status'],'REFUSED')
if __name__=='__main__':unittest.main()
