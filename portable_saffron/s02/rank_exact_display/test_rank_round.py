import unittest
from fractions import Fraction as F
from rank_round import display,root_units
class Test(unittest.TestCase):
 def test_root(self):
  self.assertEqual(root_units(F(1,3),1,6,'half_even'),577350)
  self.assertEqual(root_units(F(1,3),-1,6,'half_even'),-577350)
 def test_ties(self):
  for mode,v in [('half_even',2),('half_away',3)]:
   self.assertEqual(root_units(F(1,16),1,1,mode),v);self.assertEqual(root_units(F(1,16),-1,1,mode),-v)
 def test_percent(self):
  a=display({'items':[dict(id='a',left='0',right='0'),dict(id='b',left='0',right='1'),dict(id='c',left='1',right='1'),dict(id='d',left='1',right='1')],'places':0,'mode':'half_even'})
  self.assertEqual(sum(a['percent_units'].values()),100);self.assertEqual(a['percent_units'],dict(concordant=33,discordant=0,left_tie=17,right_tie=33,both_tie=17));self.assertEqual(a['tau_b_units'],1)
 def test_undefined(self):
  a=display({'items':[dict(id='a',left='0',right='0'),dict(id='b',left='0',right='0')],'places':3,'mode':'half_away'});self.assertIsNone(a['tau_b_units']);self.assertEqual(a['percent_units']['both_tie'],100000)
 def test_refuse(self):
  for p,m in [(7,'half_even'),(True,'half_even'),(0,'invalid')]:
   with self.assertRaises(ValueError):display({'items':[],'places':p,'mode':m})
