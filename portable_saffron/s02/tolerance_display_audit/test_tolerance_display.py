import unittest
from tolerance_display import evaluate
class Test(unittest.TestCase):
 def test_false_pass(self):
  d={'pairs':[{'reference':'0','candidate':'0.100000000001'}],'absolute':'0.1','relative':'0','places':1,'mode':'half_even'}
  r=evaluate(d);self.assertEqual(r['apparent_false_pass'],1);self.assertFalse(r['records'][0]['within']);self.assertTrue(r['records'][0]['display_within']);self.assertEqual(r['records'][0]['display_candidate'],'0.1')
 def test_false_fail(self):
  d={'pairs':[{'reference':'0.049','candidate':'0.051'}],'absolute':'0.01','relative':'0','places':1,'mode':'half_even'}
  r=evaluate(d);self.assertEqual(r['apparent_false_fail'],1);self.assertTrue(r['records'][0]['within']);self.assertFalse(r['records'][0]['display_within'])
 def test_ties(self):
  base={'pairs':[{'reference':'0','candidate':'0.05'}],'absolute':'0.04','relative':'0','places':1}
  self.assertEqual(evaluate(dict(base,mode='half_even'))['apparent_false_pass'],1)
  self.assertEqual(evaluate(dict(base,mode='half_up'))['apparent_false_pass'],0)
 def test_reference_changes_limit(self):
  r=evaluate({'pairs':[{'reference':'1.049','candidate':'1.151'}],'absolute':'0','relative':'0.1','places':1,'mode':'half_even'})['records'][0]
  self.assertEqual(r['limit'],'1049/10000');self.assertEqual(r['display_limit'],'1/10');self.assertTrue(r['within']);self.assertFalse(r['display_within'])
 def test_max(self):
  r=evaluate({'pairs':[{'reference':'1/3','candidate':'1/3'}]*128,'absolute':'0','relative':'0','places':40,'mode':'half_up'});self.assertEqual(r['unchanged_decisions'],128);self.assertEqual(r['apparent_false_pass'],0)
 def test_bounds(self):
  base={'pairs':[{'reference':'0','candidate':'0'}],'absolute':'0','relative':'0','places':1,'mode':'half_even'}
  for b in [dict(base,places=True),dict(base,places=41),dict(base,mode='bad'),dict(base,absolute='-1'),dict(base,pairs=[])]:
   with self.assertRaises(ValueError):evaluate(b)
