import unittest,math
from pocket_executor import Executor
from galaxy_compute import CASES
from p12f_statistics import NAMES
def match(t,x,y):
 if isinstance(y,dict):t.assertEqual(set(x),set(y));[match(t,x[k],v) for k,v in y.items()]
 elif isinstance(y,list):t.assertEqual(len(x),len(y));[match(t,a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):t.assertTrue(math.isclose(x,y,rel_tol=1e-8,abs_tol=2e-11),(x,y))
 else:t.assertEqual(x,y)
class StatisticalWave6(unittest.TestCase):
 def setUp(self):self.e=Executor(lambda *a:self.fail('network'))
 def test_contracts(self):
  for c in CASES:
   if c['route'] not in NAMES:continue
   r=self.e.run(c['route'],c['args'],'execute');self.assertEqual(r['status'],'EXECUTED');match(self,r['result'],c['expected'])
   self.assertEqual(self.e.run(c['route'],c['invalid'],'execute')['status'],'REFUSED')
 def test_extreme_interval_and_tied_rank(self):
  for k in (0,256):
   r=self.e.run('stats.clopper_pearson',{'trials':256,'successes':k,'alpha':1e-6},'execute')['result']
   self.assertAlmostEqual(r['upper'] if k==0 else 1-r['lower'],1-(5e-7)**(1/256))
  r=self.e.run('forecast.ensemble_rank_histogram',{'actual':[0]*256,'ensemble':[[0]*32]*256},'execute')['result']
  self.assertAlmostEqual(sum(r['rank_counts']),256);self.assertAlmostEqual(r['chi_square_descriptive'],0)
