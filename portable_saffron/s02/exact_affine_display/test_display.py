import unittest
from display import evaluate,present,round_value
from fractions import Fraction as F
class Tests(unittest.TestCase):
 def test_ties(self):
  self.assertEqual([round_value(F(x),0,'half_even') for x in ['-5/2','-3/2','-1/2','1/2','3/2','5/2']],['-2','-2','0','0','2','2'])
  self.assertEqual([round_value(F(x),0,'half_up') for x in ['-1/2','1/2','5/2']],['-1','1','3'])
 def test_collision(self):
  r=present([['1/100','0'],['2/100','0'],['1/100','0'],['2','0']],0,'half_even')
  # exact values arrive canonical from the affine evaluator.
  self.assertEqual(r['display_collisions'],[{'display':['0','0'],'indices':[0,1,2]}]);self.assertEqual(r['distinct_exact_points'],3);self.assertEqual(r['rows'][0]['display_minus_exact'],['-1/100','0'])
 def test_transform(self):
  r=evaluate({'matrix':[['1','0','1/3'],['0','1','0']],'points':[['0','1/2']],'places':2,'mode':'half_even'})
  self.assertEqual(r['transformed'],[['1/3','1/2']]);self.assertEqual(r['presentation']['rows'][0]['display'],['0.33','0.50']);self.assertEqual(r['presentation']['rows'][0]['display_minus_exact'],['-1/300','0'])
 def test_bound(self):
  r=present([[str(i)+'/1000','0'] for i in range(64)],32,'half_up');self.assertEqual(len(r['rows']),64);self.assertFalse(r['display_collisions'])
 def test_refusal(self):
  for q,m in [(-1,'half_even'),(33,'half_even'),(True,'half_even'),(1,'floor'),(1,False)]:
   with self.assertRaises(ValueError):present([['0','0']],q,m)
if __name__=='__main__':unittest.main()
