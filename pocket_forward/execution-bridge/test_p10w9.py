import json,unittest,copy
from pathlib import Path
from pocket_executor import Executor
C=json.loads(Path(__file__).with_name('p10w9-cases.json').read_text())
class P10Wave9(unittest.TestCase):
 def test_oracles(self):
  e=Executor(lambda *a:self.fail("Unexpected network"))
  for c in C['positive']:
   with self.subTest(route=c['route']):
    inputs=copy.deepcopy(c['args'])
    z=e.run(c['route'],c['args'],'execute');self.assertEqual(z['status'],'EXECUTED',z);self.assertEqual(z['result'],c['expected']);self.assertEqual(inputs,c['args']);self.assertIsNotNone(e.describe(c['route'])['input_schema'])
  for c in C['negative']:
   with self.subTest(route=c['route']):
    inputs=copy.deepcopy(c['args']);z=e.run(c['route'],c['args'],'execute');self.assertEqual(z['status'],'REFUSED',z);self.assertFalse(z['attempted']);self.assertEqual(inputs,c['args'])
 def test_report_workflow(self):
  from workflow import run_workflow
  w=run_workflow(Executor(lambda *a:self.fail("Unexpected network")),C['workflow']['steps'],'execute')
  self.assertEqual(w['status'],'WORKFLOW_EXECUTED',w)
  self.assertEqual(w['steps'][0]['receipt']['result']['accepted_indices'],[0,1,2])
  got=w['steps'][2]['receipt']['result']['text']
  import csv,io
  actual=list(csv.reader(io.StringIO(got)));expected=list(csv.reader(io.StringIO(C['workflow']['expected_csv'])))
  self.assertEqual(actual[0],expected[0]);self.assertEqual(len(actual),len(expected))
  for x,y in zip(actual[1:],expected[1:]):
   self.assertEqual(x[:2],y[:2]);self.assertEqual(list(map(float,x[2:])),list(map(float,y[2:])))
if __name__=='__main__':unittest.main()
