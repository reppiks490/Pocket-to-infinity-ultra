import unittest
from pair_tolerance import evaluate,compare,parse,load
class Test(unittest.TestCase):
 def test_exact_boundary(self):
  r=compare(parse('100'),parse('101'),parse('0.1'),parse('0.01'));self.assertEqual(r['limit'],'1');self.assertTrue(r['within']);self.assertEqual(r['margin'],'0')
  r=compare(parse('100'),parse('101.000000000001'),parse('0.1'),parse('0.01'));self.assertFalse(r['within']);self.assertEqual(r['margin'],'-1/1000000000000')
 def test_zero(self):
  r=compare(parse('0'),parse('0'),parse('0'),parse('0.1'));self.assertTrue(r['within']);self.assertIsNone(r['relative_error'])
  r=compare(parse('0'),parse('-1/10'),parse('0.1'),parse('0.1'));self.assertTrue(r['within']);self.assertEqual(r['signed_error'],'-1/10');self.assertEqual(r['governing'],'absolute')
 def test_negative(self):
  r=compare(parse('-100'),parse('-101'),parse('0'),parse('0.01'));self.assertEqual(r['relative_error'],'1/100');self.assertEqual(r['signed_error'],'-1');self.assertTrue(r['within'])
 def test_equal_thresholds(self):
  r=compare(parse('1'),parse('1.5'),parse('0.5'),parse('0.5'));self.assertEqual(r['governing'],'both');self.assertTrue(r['within'])
 def test_summary(self):
  r=evaluate({'pairs':[{'reference':'1','candidate':'1.1'},{'reference':'0','candidate':'0.2'}],'absolute':'0.1','relative':'0'})
  self.assertEqual((r['passed'],r['failed'],r['max_abs_error']),(1,1,'1/5'));self.assertEqual(r['pass_fraction'],'1/2')
  self.assertEqual(evaluate({'pairs':[{'reference':'0','candidate':'0'}]*128,'absolute':'0','relative':'0'})['passed'],128)
 def test_refusals(self):
  for a in [{'pairs':[],'absolute':'0','relative':'0'},{'pairs':[{}],'absolute':'0','relative':'0'},{'pairs':[{'reference':'1','candidate':'2'}],'absolute':'-1','relative':'0'},{'pairs':[{'reference':'1','candidate':'2'}],'absolute':'0','relative':'-1'},{'pairs':[{'reference':'1','candidate':False}],'absolute':'0','relative':'0'}]:
   with self.assertRaises(ValueError):evaluate(a)
  for v in ['1/0',' 1','NaN','1e6','1234567890123']:
   with self.assertRaises(ValueError):parse(v)
  with self.assertRaises(ValueError):load('{"x":1,"x":2}')
