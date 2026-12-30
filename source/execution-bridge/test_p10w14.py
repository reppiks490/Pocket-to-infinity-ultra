import json,unittest,copy
from pathlib import Path
from pocket_executor import Executor
C=json.loads(Path(__file__).with_name('p10w14-cases.json').read_text())
class P10Wave14(unittest.TestCase):
 def test_oracles(self):
  e=Executor(lambda *a:self.fail("Unexpected network"))
  for c in C['positive']:
   with self.subTest(route=c['route']):
    inputs=copy.deepcopy(c['args'])
    z=e.run(c['route'],c['args'],'execute');self.assertEqual(z['status'],'EXECUTED',z);self.assertEqual(z['result'],c['expected']);self.assertEqual(inputs,c['args']);self.assertIsNotNone(e.describe(c['route'])['input_schema'])
  for c in C['negative']:
   with self.subTest(route=c['route']):
    inputs=copy.deepcopy(c['args']);z=e.run(c['route'],c['args'],'execute');self.assertEqual(z['status'],'REFUSED',z);self.assertFalse(z['attempted']);self.assertEqual(inputs,c['args'])
 def test_ticket_workflow(self):
  from workflow import run_workflow
  w=run_workflow(Executor(lambda *a:self.fail("Unexpected network")),C['workflow']['steps'],'execute')
  self.assertEqual(w['status'],'WORKFLOW_EXECUTED',w);by={x['id']:x['receipt']['result'] for x in w['steps']}
  self.assertEqual(by['resolve']['superseded_indices'],[0]);self.assertEqual(by['counts']['groups'],[{'value':'closed','count':1},{'value':'new','count':1}])
  self.assertEqual(by['rejects']['text'],C['workflow']['expected_rejects'])
  self.assertEqual(by['csv']['text'],C['workflow']['expected_csv'])
if __name__=='__main__':unittest.main()
