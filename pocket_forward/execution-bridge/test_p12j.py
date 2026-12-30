import unittest,math
from pocket_executor import Executor
from galaxy_compute import CASES
from p12j_statistics import NAMES
def match(t,x,y):
 if isinstance(y,dict):t.assertEqual(set(x),set(y));[match(t,x[k],v) for k,v in y.items()]
 elif isinstance(y,list):t.assertEqual(len(x),len(y));[match(t,a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):t.assertTrue(math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-10),(x,y))
 else:t.assertEqual(x,y)
class StatisticalWave10(unittest.TestCase):
 def setUp(self):self.e=Executor(lambda *a:self.fail("network"))
 def test_contracts(self):
  for c in CASES:
   if c["route"] not in NAMES:continue
   r=self.e.run(c["route"],c["args"],"execute");self.assertEqual(r["status"],"EXECUTED");match(self,r["result"],c["expected"])
   self.assertEqual(self.e.run(c["route"],c["invalid"],"execute")["status"],"REFUSED")
