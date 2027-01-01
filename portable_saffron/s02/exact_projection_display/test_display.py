import unittest
from fractions import Fraction as F
from display import evaluate,fixed
class Tests(unittest.TestCase):
 def test_drift(self):
  r=evaluate({'vector':['3','4'],'axis':['1','1'],'places':0,'mode':'half_even'})['presentation'];self.assertEqual(r['rows'][0]['projection_display'],'4');self.assertEqual(r['rows'][0]['residual_display'],'0');self.assertEqual(r['rows'][0]['reconstruction_minus_exact'],'1');self.assertEqual(r['rows'][1]['reconstruction_minus_exact'],'0')
  r=evaluate({'vector':['1','0'],'axis':['1','2'],'places':0,'mode':'half_even'})['presentation'];self.assertEqual(r['rounded_residual_dot_exact_axis'],'1');self.assertEqual(r['rounded_residual_dot_bound'],'3/2')
 def test_ties(self):
  self.assertEqual(fixed(F('-1/2'),0,'half_up'),'-1');self.assertEqual(fixed(F('-1/2'),0,'half_even'),'0')
 def test_zero(self):
  r=evaluate({'vector':['1'],'axis':['0'],'places':2,'mode':'half_even'})['presentation'];self.assertIsNone(r['rows'][0]['projection_display']);self.assertIsNone(r['rounded_residual_dot_exact_axis'])
 def test_max(self):
  r=evaluate({'vector':[str(i)+'/17' for i in range(32)],'axis':[str(i+1)+'/19' for i in range(32)],'places':32,'mode':'half_up'})['presentation'];self.assertEqual(len(r['rows']),32)
 def test_refusal(self):
  o={'vector':['1'],'axis':['1'],'places':0,'mode':'half_even'}
  for v in ({**o,'places':-1},{**o,'places':33},{**o,'places':True},{**o,'mode':'floor'},{**o,'mode':False}):
   with self.assertRaises(ValueError):evaluate(v)
if __name__=='__main__':unittest.main()
