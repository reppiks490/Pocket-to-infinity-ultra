import unittest
from matrix_round import round_matrix
class Test(unittest.TestCase):
 def test_balanced(self):
  d={'matrix':[['1/2','1/2'],['1/2','1/2']],'row_targets':['1','1'],'column_targets':['1','1']}
  r=round_matrix(d);self.assertEqual(r['status'],'feasible');self.assertEqual(r['rounded'],[['1','0'],['0','1']]);self.assertEqual(r['grand_total'],'2')
 def test_infeasible(self):
  r=round_matrix({'matrix':[['1/2','0'],['0','1/2']],'row_targets':['1','0'],'column_targets':['0','1']});self.assertEqual(r['status'],'infeasible');self.assertIsNone(r['rounded'])
 def test_reroute(self):
  d={'matrix':[['1/2','1/2'],['1/2','0']],'row_targets':['1','1'],'column_targets':['1','1']};r=round_matrix(d);self.assertEqual(r['rounded'],[['0','1'],['1','0']])
 def test_max(self):
  d={'matrix':[['1000000000000000001/2']*8 for _ in range(8)],'row_targets':['4000000000000000004']*8,'column_targets':['4000000000000000004']*8};r=round_matrix(d);self.assertEqual(r['status'],'feasible');self.assertEqual(r['grand_total'],'32000000000000000032')
 def test_refusals(self):
  d={'matrix':[['1/2']],'row_targets':['1'],'column_targets':['1']}
  for x in ({**d,'matrix':[['-1']]},{**d,'row_targets':['2']},{**d,'column_targets':['0']},{**d,'matrix':[['1/2','1/2']]},{**d,'matrix':[['0']]*9}):
   with self.assertRaises(ValueError):round_matrix(x)
