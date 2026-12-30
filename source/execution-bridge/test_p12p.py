import json,math,unittest
from pathlib import Path
from pocket_executor import Executor
class P12PTest(unittest.TestCase):
 def test_independent_cases(self):
  data=json.loads((Path(__file__).parent.parent/'p12p-references.json').read_text());e=Executor(lambda *a: (_ for _ in ()).throw(AssertionError('network')))
  for row in data['valid']:
   with self.subTest(route=row['route']):
    r=e.run(row['route'],row['args'],'execute');self.assertEqual(r['status'],'EXECUTED');self.assertEqual(r['result'],row['python_result'])
  for row in data['invalid']:
   self.assertEqual(e.run(row['route'],row['args'],'execute')['status'],'REFUSED')
   self.assertEqual(e.run(row['route'],row['args'],'plan')['status'],'REFUSED')
