import unittest
from fractions import Fraction as F
from concentration_display import evaluate
class Test(unittest.TestCase):
 def test_tie(self):
  for mode,want in [('half_even','0'),('half_up','1')]:
   r=evaluate(dict(values=['0','1','3'],places=0,mode=mode));self.assertEqual(r['presentation']['gini_display'],want)
 def test_bound(self):
  r=evaluate(dict(values=['1','2','8'],places=2,mode='half_even'));p=r['presentation'];self.assertTrue(all(abs(F(x[k]))<=F(p['error_bound']) for x in p['rows'] for k in ('population_share_error','cumulative_share_error')))
 def test_zero(self):self.assertIsNone(evaluate(dict(values=['0'],places=2,mode='half_up'))['presentation']['gini_display'])
 def test_max(self):self.assertEqual(evaluate(dict(values=['0']*63+['1'],places=32,mode='half_even'))['presentation']['gini_display'],'0.984375'+'0'*26)
 def test_refusal(self):
  for p,m in [(-1,'half_up'),(33,'half_up'),(True,'half_up'),(0,'other')]:
   with self.assertRaises(ValueError):evaluate(dict(values=['1'],places=p,mode=m))
if __name__=='__main__':unittest.main()
