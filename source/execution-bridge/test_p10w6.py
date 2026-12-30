import json,unittest,copy
from pathlib import Path
from pocket_executor import Executor
C=json.loads(Path(__file__).with_name('p10w6-cases.json').read_text())
class P10Wave6(unittest.TestCase):
 def test_oracles(self):
  e=Executor(lambda *a:self.fail("Unexpected network"))
  for c in C['positive']:
   with self.subTest(route=c['route']):
    inputs=copy.deepcopy(c['args'])
    z=e.run(c['route'],c['args'],'execute');self.assertEqual(z['status'],'EXECUTED',z);self.assertEqual(z['result'],c['expected']);self.assertEqual(inputs,c['args']);self.assertIsNotNone(e.describe(c['route'])['input_schema'])
  for c in C['negative']:
   with self.subTest(route=c['route']):
    inputs=copy.deepcopy(c['args']);z=e.run(c['route'],c['args'],'execute');self.assertEqual(z['status'],'REFUSED',z);self.assertFalse(z['attempted']);self.assertEqual(inputs,c['args'])
if __name__=='__main__':unittest.main()
