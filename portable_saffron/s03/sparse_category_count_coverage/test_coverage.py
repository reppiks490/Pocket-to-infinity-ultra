import unittest
from histogram_coverage import audit
class Test(unittest.TestCase):
 def test_sparse(self):
  d={'categories':['a','b','c'],'left':{'a':'0','b':'2','c':None},'right':{'a':'1','b':'1'}};r=audit(d);self.assertEqual(r['paired_fraction'],'2/3');self.assertIsNone(r['full']);self.assertEqual(r['known']['total_variation'],'1/2');self.assertEqual(r['rows'][2]['right']['state'],'absent')
 def test_types(self):
  d={'categories':['a','b','c','d'],'left':{'a':True,'b':' ','c':'💡','d':'0'},'right':{'d':'0'}};r=audit(d);self.assertEqual([x['left']['state']for x in r['rows']],['invalid','blank','invalid','observed']);self.assertIsNone(r['known']);self.assertEqual(r['left']['observed_total'],'0')
 def test_complete(self):
  d={'categories':['a'],'left':{'a':'1'},'right':{'a':'2'}};r=audit(d);self.assertEqual(r['known'],r['full']);self.assertEqual(r['status'],'complete')
  d['left']['a']='0';r=audit(d);self.assertEqual(r['status'],'invalid_zero_total');self.assertIsNone(r['full'])
 def test_max_refusal(self):
  k=[f'c{i}'for i in range(128)];d={'categories':k,'left':{x:'1'for x in k},'right':{x:'2'for x in k}}
  self.assertEqual(audit(d)['paired'],128)
  for bad in ({**d,'categories':k+['extra']},{**d,'left':{'extra':'1'}},{**d,'right':[]}):
   with self.assertRaises(ValueError):audit(bad)
