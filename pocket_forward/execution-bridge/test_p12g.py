import unittest,math
from pocket_executor import Executor
from galaxy_compute import CASES
from p12g_statistics import NAMES
def match(t,x,y):
 if isinstance(y,dict):t.assertEqual(set(x),set(y));[match(t,x[k],v) for k,v in y.items()]
 elif isinstance(y,list):t.assertEqual(len(x),len(y));[match(t,a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):t.assertTrue(math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-10),(x,y))
 else:t.assertEqual(x,y)
class StatisticalWave7(unittest.TestCase):
 def setUp(self):self.e=Executor(lambda *a:self.fail("network"))
 def test_contracts(self):
  for c in CASES:
   if c["route"] not in NAMES:continue
   r=self.e.run(c["route"],c["args"],"execute");self.assertEqual(r["status"],"EXECUTED");match(self,r["result"],c["expected"])
   self.assertEqual(self.e.run(c["route"],c["invalid"],"execute")["status"],"REFUSED")
 def test_exact_rank_and_scale(self):
  r=self.e.run("stats.spearman_permutation_exact",{"x":list(range(8)),"y":list(range(8))},"execute")["result"];self.assertEqual(r["extreme"],2);self.assertEqual(r["p_value"],2/math.factorial(8))
  a=self.e.run("forecast.partial_autocorrelation",{"values":[1,4,2,5,0,2],"max_lag":3},"execute")["result"]
  b=self.e.run("forecast.partial_autocorrelation",{"values":[100,400,200,500,0,200],"max_lag":3},"execute")["result"]
  match(self,a["pacf"],b["pacf"]);self.assertAlmostEqual(a["innovation_variance"]*10000,b["innovation_variance"])
