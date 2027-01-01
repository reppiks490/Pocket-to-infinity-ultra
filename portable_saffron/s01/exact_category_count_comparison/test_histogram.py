import unittest
from histogram_compare import compare
class Test(unittest.TestCase):
 def test_same_proportions(self):
  r=compare({'categories':['a','b'],'left':{'a':'1','b':'3'},'right':{'a':'2','b':'6'}});self.assertEqual(r['total_variation'],'0');self.assertEqual(r['raw_jaccard'],'1/2');self.assertEqual(r['share_overlap'],'1')
 def test_disjoint(self):
  r=compare({'categories':['a','b'],'left':{'a':'5','b':'0'},'right':{'a':'0','b':'2'}});self.assertEqual(r['total_variation'],'1');self.assertEqual(r['share_overlap'],'0');self.assertEqual(r['raw_jaccard'],'0')
 def test_large(self):
  r=compare({'categories':['a','b'],'left':{'a':'1000000000000000000','b':'1000000000000000001'},'right':{'a':'1000000000000000001','b':'1000000000000000000'}});self.assertEqual(r['total_variation'],'1/2000000000000000001');self.assertTrue(r['float_count_collision'])
 def test_max(self):
  k=[f'c{i}'for i in range(128)];r=compare({'categories':k,'left':{c:'1'for c in k},'right':{c:'2'for c in k}});self.assertEqual(len(r['bins']),128);self.assertEqual(r['total_variation'],'0')
 def test_refusals(self):
  d={'categories':['a'],'left':{'a':'1'},'right':{'a':'1'}}
  for a in ({**d,'categories':['a','a']},{**d,'left':{}},{**d,'right':{'a':'0'}},{**d,'left':{'a':'-1'}},{**d,'categories':['a']*129}):
   with self.assertRaises(ValueError):compare(a)
