import unittest
from concentration import evaluate
class Test(unittest.TestCase):
 def test_example(self):
  r=evaluate({'values':['0','1','3']});self.assertEqual((r['gini'],r['total'],r['mean']),('1/2','4','4/3'));self.assertEqual(r['rows'][1]['cumulative_share'],'1/4')
 def test_equal(self):self.assertEqual(evaluate({'values':['1/3']*64})['gini'],'0')
 def test_zero(self):self.assertIsNone(evaluate({'values':['0','0']})['gini'])
 def test_max(self):
  r=evaluate({'values':['0']*63+['1']});self.assertEqual(r['gini'],'63/64')
  self.assertEqual(evaluate({'values':['10000000000000000000000','10000000000000000000001']})['gini'],'1/40000000000000000000002')
 def test_refusal(self):
  for x in ([],['-1'],[True],['1/0'],['1']*65,['1e3']):
   with self.assertRaises(ValueError):evaluate({'values':x})
if __name__=='__main__':unittest.main()
