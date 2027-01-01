import unittest
from sparse_contingency import sparse
class Test(unittest.TestCase):
 def test_states(self):
  d={'cells':[[{}, {'value':None},{'value':0}],[{'value':' '},{'value':False},{'value':4}]],'places':2,'mode':'half_even'}
  r=sparse(d);self.assertEqual(r['counts'],{'absent':1,'null':1,'blank':1,'invalid':1,'observed':2});self.assertEqual(r['observed_cells'],2);self.assertEqual(r['coverage'],'1/3');self.assertEqual(r['observed_total'],4);self.assertIsNone(r['full_total']);self.assertEqual(r['column_margins'][2]['full_total'],4);self.assertIsNone(r['row_margins'][0]['full_total']);self.assertTrue(all(c['expected'] is None for c in r['cells']))
 def test_complete(self):
  r=sparse({'cells':[[{'value':1},{'value':0}],[{'value':0},{'value':1}]],'places':0,'mode':'half_even'})
  self.assertEqual(r['full_total'],2);self.assertEqual(r['descriptive_chi_square'],'2');self.assertEqual(r['display_total'],'0');self.assertEqual(r['display_total_error'],'-2')
 def test_zero(self):
  r=sparse({'cells':[[{'value':0}]*2]*2,'places':2,'mode':'half_even'});self.assertEqual(r['full_total'],0);self.assertIsNone(r['descriptive_chi_square']);self.assertTrue(r['complete'])
  r=sparse({'cells':[[{}]*2]*2,'places':2,'mode':'half_even'});self.assertEqual(r['observed_total'],0);self.assertIsNone(r['full_total']);self.assertFalse(r['complete'])
 def test_max(self):
  r=sparse({'cells':[[{'value':999999999999}]*16]*16,'places':40,'mode':'half_up'});self.assertEqual(r['full_total'],256*999999999999);self.assertEqual(r['display_total_error'],'0');self.assertEqual(len(r['cells']),256)
 def test_invalid(self):
  base={'cells':[[{},{}],[{},{}]],'places':1,'mode':'half_even'}
  for d in [dict(base,cells=[]),dict(base,cells=[[{},{}],[{}, {'x':1}]]),dict(base,cells=[[{},{}],[{},True]]),dict(base,places=True),dict(base,mode='bad')]:
   with self.assertRaises(ValueError):sparse(d)
