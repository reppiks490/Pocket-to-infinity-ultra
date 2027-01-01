import unittest
from sparse_projection import evaluate
def o(items):return dict(items=items,places=0,mode='half_even')
class Tests(unittest.TestCase):
 def test_partial(self):
  r=evaluate(o([{'id':'a','vector':'1','axis':'1'},{'id':'b','vector':'0','axis':'2'},{'id':'c','vector':'1'}]))
  self.assertEqual(r['paired'],2);self.assertEqual(r['observed_status'],'defined');self.assertEqual(r['complete_status'],'unknown');self.assertEqual(r['records'][0]['projection'],'1/5');self.assertIsNone(r['records'][2]['projection']);self.assertEqual(r['observed_presentation']['rounded_residual_dot_exact_axis'],'1')
 def test_zero_and_none(self):
  r=evaluate(o([{'id':'a','vector':'1','axis':'0'},{'id':'b'}]));self.assertEqual(r['observed_status'],'undefined_zero_axis');self.assertEqual(r['complete_status'],'unknown');self.assertIsNone(r['records'][0]['projection'])
  r=evaluate(o([{'id':'a'}]));self.assertEqual(r['observed_status'],'unknown_no_pairs');self.assertIsNone(r['observed_metrics'])
 def test_typed(self):
  r=evaluate(o([{'id':'a','vector':None,'axis':'0'},{'id':'b','vector':' ','axis':True},{'id':'c','vector':'0','axis':'1'}]))
  self.assertEqual(r['states']['vector'],{'absent':0,'null':1,'blank':1,'invalid':0,'observed':1});self.assertEqual(r['records'][2]['vector'],'0');self.assertEqual(r['records'][0]['vector_raw_json'],'null')
 def test_max_and_normalized(self):
  r=evaluate(o([{'id':str(i),'vector':'0.'+'1'*22,'axis':'1'} for i in range(32)]));self.assertTrue(r['complete']);self.assertEqual(r['paired'],32);self.assertGreater(len(r['records'][0]['vector']),24)
 def test_refusal(self):
  for x in (o([]),o([{'id':'a'}]*2),o([{'id':'x y'}]),o([{'id':str(i)} for i in range(33)]),{**o([{'id':'a'}]),'mode':'floor'}):
   with self.assertRaises(ValueError):evaluate(x)
if __name__=='__main__':unittest.main()
