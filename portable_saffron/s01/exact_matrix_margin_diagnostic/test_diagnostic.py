import unittest
from matrix_diagnostic import diagnose
class Test(unittest.TestCase):
 def test_half(self):
  a=diagnose({'matrix':[['1/2','1/2'],['1/2','1/2']],'mode':'half_even'});self.assertEqual(a['exact_rows'],['1','1']);self.assertEqual(a['row_errors'],['-1','-1']);self.assertEqual(a['exact_total'],'2');self.assertEqual(a['rounded_total'],'0')
 def test_up(self):
  a=diagnose({'matrix':[['1/2','1/2'],['1/2','1/2']],'mode':'half_up'});self.assertEqual(a['row_errors'],['1','1']);self.assertEqual(a['rounded_total'],'4')
 def test_float(self):
  a=diagnose({'matrix':[['1000000000000000000','1000000000000000001']],'mode':'half_even'});self.assertTrue(a['float_collision']);self.assertEqual(a['exact_total'],'2000000000000000001')
 def test_max(self):
  a=diagnose({'matrix':[['1/3']*8 for _ in range(8)],'mode':'half_even'});self.assertEqual(a['exact_total'],'64/3');self.assertEqual(a['column_errors'],['-8/3']*8)
 def test_refusals(self):
  for d in ({'matrix':[['-1']],'mode':'half_even'},{'matrix':[['1/0']],'mode':'half_even'},{'matrix':[['1'],['1','2']],'mode':'half_even'},{'matrix':[['0']]*9,'mode':'half_even'},{'matrix':[['1']],'mode':'odd'}):
   with self.assertRaises(ValueError):diagnose(d)
