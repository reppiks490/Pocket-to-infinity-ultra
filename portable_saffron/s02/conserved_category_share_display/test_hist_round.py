import unittest
from histogram_round import display
class Test(unittest.TestCase):
 def test_thirds(self):
  r=display({'data':{'categories':['c','a','b'],'left':{'a':'1','b':'1','c':'1'},'right':{'a':'1','b':'2','c':'0'}},'digits':0})
  self.assertEqual([x['left_display']for x in r['bins']],['33','34','33']);self.assertEqual(r['left_units'],100);self.assertEqual(r['right_units'],100);self.assertEqual(r['difference_units'],0)
 def test_exact(self):
  r=display({'data':{'categories':['a','b'],'left':{'a':'1','b':'3'},'right':{'a':'3','b':'1'}},'digits':2});self.assertEqual([x['difference_display']for x in r['bins']],['50.00','-50.00'])
 def test_max(self):
  k=[f'c{i}'for i in range(128)];r=display({'data':{'categories':k,'left':{x:'1'for x in k},'right':{x:'2'for x in k}},'digits':6});self.assertEqual(r['left_units'],100000000);self.assertEqual(r['difference_units'],0)
 def test_refusals(self):
  d={'data':{'categories':['a'],'left':{'a':'1'},'right':{'a':'1'}},'digits':0}
  for x in ({**d,'digits':7},{**d,'digits':True},{**d,'digits':-1}):
   with self.assertRaises(ValueError):display(x)
