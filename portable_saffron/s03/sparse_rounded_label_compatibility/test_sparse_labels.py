import unittest
from sparse_labels import evaluate
def r(i,d,p=0,m='half_even'):return {'id':i,'label':{'display':d,'places':p,'mode':m}}
class Tests(unittest.TestCase):
 def test_partial(self):
  s=evaluate({'items':[r('a','0'),r('b','1',0,'half_up'),{'id':'c'}]})
  self.assertEqual(s['observed_intersection']['status'],'point');self.assertEqual(s['complete_status'],'unknown');self.assertFalse(s['complete'])
 def test_contradiction(self):
  s=evaluate({'items':[r('a','0',0,'half_up'),r('b','1',0,'half_up'),{'id':'c','label':None}]})
  self.assertEqual(s['observed_intersection']['status'],'empty');self.assertEqual(s['complete_status'],'empty')
 def test_mixed(self):
  s=evaluate({'items':[{'id':'a'},{'id':'b','label':None},{'id':'c','label':' '},{'id':'d','label':True},r('e','-0'),r('f','0')]})
  self.assertEqual(s['states'],{'absent':1,'null':1,'blank':1,'invalid':2,'observed':1});self.assertIsNone(s['records'][0]['raw_json']);self.assertEqual(s['records'][1]['raw_json'],'null');self.assertEqual(s['records'][5]['preimage']['display'],'0')
 def test_empty_and_max(self):
  s=evaluate({'items':[{'id':'x'}]});self.assertEqual(s['observed_intersection']['status'],'unknown')
  s=evaluate({'items':[r(str(i),'1.2',1) for i in range(64)]});self.assertTrue(s['complete']);self.assertEqual(s['complete_status'],'interval');self.assertEqual(len(s['observed_intersection']['lower_binding_ids']),64)
 def test_refusal(self):
  for o in ({'items':[]},{'items':[r('a','0')]*2},{'items':[{'id':'bad id'}]},{'items':[{'id':'a','other':0}]},{'items':[{'id':str(i)} for i in range(65)]}):
   with self.assertRaises(ValueError):evaluate(o)
if __name__=='__main__':unittest.main()
