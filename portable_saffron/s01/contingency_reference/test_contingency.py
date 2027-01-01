import unittest
from contingency import evaluate,load
class Test(unittest.TestCase):
 def test_known(self):
  r=evaluate({'counts':[[10,20],[20,10]]});self.assertEqual(r['total'],60);self.assertEqual(r['row_totals'],[30,30]);self.assertEqual(r['column_totals'],[30,30]);self.assertEqual(r['cells'][0]['expected'],'15');self.assertEqual(r['cells'][0]['residual'],'-5');self.assertEqual(r['descriptive_chi_square'],'20/3')
 def test_zero_margin(self):
  r=evaluate({'counts':[[0,0],[2,3]]});self.assertEqual(r['zero_expected_cells'],2);self.assertIsNone(r['cells'][0]['contribution']);self.assertEqual(r['descriptive_chi_square'],'0')
  r=evaluate({'counts':[[0,0],[0,0]]});self.assertIsNone(r['descriptive_chi_square']);self.assertIsNone(r['cells'][0]['expected'])
 def test_fraction(self):
  r=evaluate({'counts':[[1,1],[1,0]]});self.assertEqual(r['cells'][0]['expected'],'4/3');self.assertEqual(r['cells'][0]['residual'],'-1/3');self.assertEqual(r['descriptive_chi_square'],'3/4')
 def test_max(self):
  r=evaluate({'counts':[[999999999999]*16 for _ in range(16)]});self.assertEqual(r['total'],256*999999999999);self.assertEqual(r['descriptive_chi_square'],'0');self.assertEqual(len(r['cells']),256)
 def test_invariance(self):
  d=[[1,2],[3,5]];a=evaluate({'counts':d});b=evaluate({'counts':list(map(list,zip(*d)))});c=evaluate({'counts':[[3*x for x in row] for row in d]})
  from fractions import Fraction as F
  self.assertEqual(a['descriptive_chi_square'],b['descriptive_chi_square']);self.assertEqual(F(c['descriptive_chi_square']),3*F(a['descriptive_chi_square']))
 def test_invalid(self):
  for d in ({},{'counts':[]},{'counts':[[1,2]]},{'counts':[[1,2],[3]]},{'counts':[[True,1],[1,1]]},{'counts':[[1,-1],[0,1]]},{'counts':[[1,10**12],[1,1]]},{'counts':[[0]*17]*2}):
   with self.assertRaises(ValueError):evaluate(d)
  with self.assertRaises(ValueError):load('{"counts":[],"counts":[]}')
