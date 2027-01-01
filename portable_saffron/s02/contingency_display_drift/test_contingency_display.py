import unittest
from contingency_display import evaluate
class Test(unittest.TestCase):
 def test_rounding_drift(self):
  r=evaluate({'counts':[[1,1],[1,0]],'places':0,'mode':'half_even'})
  self.assertEqual([x['display_expected'] for x in r['cells']],['1','1','1','0']);self.assertEqual(r['display_total'],'3');self.assertEqual(r['display_total_error'],'0')
  r=evaluate({'counts':[[1,0],[0,1]],'places':0,'mode':'half_even'})
  self.assertEqual(r['display_total'],'0');self.assertEqual(r['display_total_error'],'-2');self.assertEqual(r['display_row_errors'],['-1','-1'])
  q=evaluate({'counts':[[1,0],[0,1]],'places':0,'mode':'half_up'});self.assertEqual(q['display_total'],'4');self.assertEqual(q['display_total_error'],'2')
 def test_zero(self):
  r=evaluate({'counts':[[0,0],[0,0]],'places':2,'mode':'half_even'});self.assertIsNone(r['display_total']);self.assertIsNone(r['cells'][0]['display_expected'])
 def test_zero_margin(self):
  r=evaluate({'counts':[[0,0],[1,2]],'places':2,'mode':'half_even'});self.assertEqual(r['cells'][0]['display_expected'],'0.00');self.assertIsNone(r['cells'][0]['contribution']);self.assertEqual(r['display_row_errors'],['0','0'])
 def test_max(self):
  r=evaluate({'counts':[[999999999999]*16 for _ in range(16)],'places':40,'mode':'half_even'});self.assertEqual(r['display_total_error'],'0');self.assertEqual(len(r['cells']),256);self.assertTrue(r['cells'][0]['display_expected'].endswith('.'+'0'*40))
 def test_invalid(self):
  base={'counts':[[1,1],[1,0]],'places':1,'mode':'half_even'}
  for d in [dict(base,places=True),dict(base,places=41),dict(base,mode='bad'),dict(base,counts=[[1,2],[3,-1]])]:
   with self.assertRaises(ValueError):evaluate(d)
