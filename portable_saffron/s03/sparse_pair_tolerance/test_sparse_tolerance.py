import unittest
from sparse_tolerance import sparse
class Test(unittest.TestCase):
 def test_states(self):
  d={'pairs':[{}, {'reference':None,'candidate':'0'},{'reference':' ','candidate':False},{'reference':'0','candidate':'bad'},{'reference':'0','candidate':'0'},{'reference':'0','candidate':'0.010000000001'}],'absolute':'0.01','relative':'0','places':1,'mode':'half_even'}
  r=sparse(d);self.assertEqual(r['reference_counts'],{'absent':1,'null':1,'blank':1,'invalid':0,'observed':3});self.assertEqual(r['candidate_counts'],{'absent':1,'null':0,'blank':0,'invalid':2,'observed':3});self.assertEqual(r['observed_pairs'],2);self.assertEqual(r['coverage'],'1/3');self.assertEqual(r['observed_passed'],1);self.assertEqual(r['apparent_false_pass'],1);self.assertIsNone(r['full_passed']);self.assertIsNone(r['records'][1]['within'])
 def test_complete(self):
  r=sparse({'pairs':[{'reference':'0.049','candidate':'0.051'},{'reference':'0','candidate':'0'}],'absolute':'0.01','relative':'0','places':1,'mode':'half_even'})
  self.assertEqual(r['full_passed'],2);self.assertEqual(r['full_display_passed'],1);self.assertEqual(r['apparent_false_fail'],1)
 def test_empty_observed(self):
  r=sparse({'pairs':[{}],'absolute':'0','relative':'0','places':1,'mode':'half_even'})
  self.assertEqual(r['observed_pairs'],0);self.assertIsNone(r['observed_pass_fraction']);self.assertIsNone(r['observed_max_abs_error']);self.assertIsNone(r['full_passed'])
 def test_max(self):
  r=sparse({'pairs':[{'reference':'1/3','candidate':'1/3'}]*128,'absolute':'0','relative':'0','places':40,'mode':'half_up'});self.assertEqual(r['full_passed'],128);self.assertEqual(r['observed_max_abs_error'],'0')
 def test_refusals(self):
  base={'pairs':[{}],'absolute':'0','relative':'0','places':1,'mode':'half_even'}
  for d in [dict(base,pairs=[]),dict(base,pairs=[{'x':1}]),dict(base,pairs=[False]),dict(base,absolute='-1'),dict(base,places=True),dict(base,mode='bad')]:
   with self.assertRaises(ValueError):sparse(d)
