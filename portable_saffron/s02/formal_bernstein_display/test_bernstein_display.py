import unittest
from fractions import Fraction as F
from bernstein_display import enclose,evaluate
class Test(unittest.TestCase):
 def test_outward(self):
  r=enclose(['-1/3','1/3'],2);self.assertEqual(r['display'],['-0.34','0.34']);self.assertEqual(r['overhang'],['1/150','1/150'])
 def test_exact(self):
  r=enclose(['0','1/4'],2);self.assertEqual(r['display'],['0.00','0.25']);self.assertEqual(r['overhang'],['0','0'])
 def test_tight_enclosures(self):
  r=evaluate({'power':['0','1','-1'],'degree':2,'queries':['1/2'],'places':1})
  self.assertEqual(r['display_bounds']['global']['display'],['0.0','0.5']);self.assertEqual(r['display_bounds']['subdivision']['display'],['0.0','0.3']);self.assertEqual(r['queries'][0]['value'],'1/4')
 def test_high_precision(self):
  r=enclose(['-1/999999999999','1/999999999999'],40)
  self.assertLessEqual(F(r['display'][0]),-F(1,999999999999));self.assertGreaterEqual(F(r['display'][1]),F(1,999999999999));self.assertEqual(len(r['display'][1].split('.')[1]),40)
 def test_refusals(self):
  d={'power':['1'],'degree':0,'queries':['0'],'places':2}
  for p in [-1,41,True,'2']:
   with self.assertRaises(ValueError):evaluate(dict(d,places=p))
