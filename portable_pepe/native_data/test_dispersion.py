import unittest
from fractions import Fraction as F
from dispersion import evaluate,load
def e(*v):return evaluate(dict(values=list(v)))
class Test(unittest.TestCase):
 def test_odd(self):
  r=e('1','2','100');self.assertEqual(r['median'],'2');self.assertEqual(r['median_absolute_deviation'],'1');self.assertEqual(r['mean_absolute_deviation_about_median'],'33')
 def test_even(self):
  r=e('0','2','4','8');self.assertEqual(r['median'],'3');self.assertEqual(r['median_absolute_deviation'],'2');self.assertEqual(r['mean'],'7/2')
 def test_equal_and_single(self):
  for v in [('1',),('0','0','0')]:
   r=e(*v);self.assertEqual(r['median_absolute_deviation'],'0');self.assertEqual(r['mean_absolute_deviation_about_mean'],'0')
 def test_offset_scale(self):
  r=e('1/3','2/3','1');s=e('10','9','8');self.assertEqual(F(s['median_absolute_deviation']),3*F(r['median_absolute_deviation']))
  q=e('999999999999.000000000001','999999999999.000000000002','999999999999.000000000003');self.assertEqual(q['median_absolute_deviation'],'1/1000000000000')
 def test_max(self):
  r=e(*(['-999999999999','999999999999']*64));self.assertEqual(r['median_absolute_deviation'],'999999999999');self.assertEqual(r['mean'],'0')
 def test_refusal(self):
  for d in ({},dict(values=[]),dict(values=[True]),dict(values=['1/0']),dict(values=['1e3']),dict(values=['0']*129),dict(values=['1234567890123'])):
   with self.assertRaises(ValueError):evaluate(d)
  with self.assertRaises(ValueError):load('{"values":[],"values":[]}')
if __name__=='__main__':unittest.main()
