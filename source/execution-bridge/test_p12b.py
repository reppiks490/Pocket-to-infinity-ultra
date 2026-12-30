import json,math,unittest
from pathlib import Path
from pocket_executor import Executor
ROWS=json.loads(Path(__file__).with_name('p12b-reference.json').read_text())
class P12b(unittest.TestCase):
 def compare(self,x,y):
  if isinstance(y,dict):
   self.assertEqual(x.keys(),y.keys())
   for k in y:self.compare(x[k],y[k])
  elif isinstance(y,list):
   self.assertEqual(len(x),len(y))
   for a,b in zip(x,y):self.compare(a,b)
  elif isinstance(y,(float,int)):self.assertTrue(math.isclose(x,y,rel_tol=1e-9,abs_tol=1e-10),(x,y))
  else:self.assertEqual(x,y)
 def test_references(self):
  ex=Executor(lambda *args:self.fail('unexpected network'))
  for row in ROWS:
   with self.subTest(route=row['route']):
    r=ex.run(row['route'],row['args'],'execute');self.assertEqual(r['status'],'EXECUTED',r);self.compare(r['result'],row['expected'])
 def test_invalid(self):
  ex=Executor()
  for row in ROWS:
   with self.subTest(route=row['route']):self.assertEqual(ex.run(row['route'],row['invalid'],'execute')['status'],'REFUSED')
 def test_matrix(self):
  ex=Executor(lambda *args:self.fail('unexpected network'))
  for row in json.loads(Path(__file__).with_name('p12b-matrix.json').read_text()):
   with self.subTest(route=row['route']):
    r=ex.run(row['route'],row['args'],'execute');self.assertEqual(r['status'],'EXECUTED',r);self.compare(r['result'],row['expected'])
