import unittest
from sequence_round import display
class Test(unittest.TestCase):
 def test_conserve(self):
  a=display({'left':['1/3','1/3','1/3'],'right':['1'],'places':0,'mode':'half_even'})
  self.assertEqual(a['units'],[1,0,0]);self.assertEqual(a['total_units'],1)
 def test_negative(self):
  a=display({'left':['-1/3','-1/3','-1/3'],'right':['1'],'places':0,'mode':'half_even'})
  self.assertEqual(a['units'],[0,0,-1]);self.assertEqual(a['total_units'],-1)
 def test_ties(self):
  for mode,value in [('half_even',0),('half_away',-1)]:
   self.assertEqual(display({'left':['-1/2'],'right':['1'],'places':0,'mode':mode})['total_units'],value)
 def test_max(self):
  a=display({'left':['1/7']*32,'right':['-1/11']*32,'places':6,'mode':'half_even'});self.assertEqual(len(a['units']),63);self.assertEqual(sum(a['units']),a['total_units'])
 def test_reject(self):
  for n,m in [(7,'half_even'),(True,'half_even'),(0,'unknown')]:
   with self.assertRaises(ValueError):display({'left':['1'],'right':['1'],'places':n,'mode':m})
