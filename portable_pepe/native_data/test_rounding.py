import unittest
from fractions import Fraction as F
from rounding import evaluate,fixed
class Tests(unittest.TestCase):
 def test_divergent(self):
  r=evaluate({'values':['0.49','0.51','0.49'],'order':2,'places':0,'mode':'half_even'})
  self.assertEqual(r['levels'][1]['rounded_exact'],['0','0']);self.assertEqual(r['levels'][1]['rounded_inputs_first'],['1','-1']);self.assertEqual(r['levels'][2]['early_minus_exact'],['-49/25']);self.assertEqual(r['levels'][2]['early_error_bound'],'2')
 def test_ties(self):
  self.assertEqual([fixed(F(v),0,'half_even') for v in ['-5/2','-3/2','-1/2','1/2','3/2','5/2']],['-2','-2','0','0','2','2']);self.assertEqual(fixed(F('-1/2'),0,'half_up'),'-1')
 def test_max(self):
  r=evaluate({'values':[str(i)+'/7' for i in range(64)],'order':8,'places':32,'mode':'half_up'});self.assertEqual(sum(len(x['exact']) for x in r['levels']),540);self.assertEqual(len(r['levels'][8]['early_minus_exact']),56)
 def test_exact_zero(self):
  r=evaluate({'values':['-1','0','1'],'order':2,'places':0,'mode':'half_even'});self.assertEqual(r['levels'][2]['early_minus_exact'],['0']);self.assertEqual(r['levels'][2]['different_display_count'],0)
 def test_refusal(self):
  o={'values':['0','1'],'order':1,'places':0,'mode':'half_even'}
  for v in ({**o,'places':-1},{**o,'places':33},{**o,'places':True},{**o,'mode':'floor'},{**o,'mode':False}):
   with self.assertRaises(ValueError):evaluate(v)
if __name__=='__main__':unittest.main()
