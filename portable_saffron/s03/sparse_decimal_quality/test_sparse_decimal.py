import unittest
from sparse_decimal import sparse
class Test(unittest.TestCase):
 def test_states(self):
  r=sparse({'positions':[{}, {'value':None},{'value':' '},{'value':False},{'value':'0'},{'value':'1/3'},{'value':'abc'}],'places':2,'mode':'half_even'})
  self.assertEqual(r['counts'],{'absent':1,'null':1,'blank':1,'invalid':2,'observed':2});self.assertEqual(r['coverage'],'2/7')
  self.assertEqual((r['observed_exact_count'],r['observed_rounded_count']),(1,1));self.assertIsNone(r['full_exact_count']);self.assertEqual(r['records'][4]['display'],'0.00')
  self.assertTrue(all(x['display'] is None for x in r['records'][:4]))
 def test_complete(self):
  r=sparse({'positions':[{'value':'0'},{'value':'1/2'}],'places':0,'mode':'half_up'})
  self.assertEqual(r['full_exact_count'],1);self.assertEqual(r['full_rounded_count'],1);self.assertEqual(r['full_max_abs_error'],'1/2')
 def test_unobserved(self):
  r=sparse({'positions':[{},{}],'places':40,'mode':'half_even'})
  self.assertEqual(r['observed_exact_count'],0);self.assertEqual(r['coverage'],'0');self.assertIsNone(r['observed_max_abs_error']);self.assertIsNone(r['full_exact_count'])
 def test_max(self):
  r=sparse({'positions':[{'value':'1/549755813888'}]*128,'places':40,'mode':'half_up'});self.assertEqual(r['full_exact_count'],128);self.assertEqual(r['observed_max_abs_error'],'0')
 def test_schema(self):
  for d in [{'positions':[],'places':2,'mode':'half_even'},{'positions':[{'other':1}],'places':2,'mode':'half_even'},{'positions':[0],'places':2,'mode':'half_even'},{'positions':[{}],'places':True,'mode':'half_even'},{'positions':[{}],'places':1,'mode':'bad'}]:
   with self.assertRaises(ValueError):sparse(d)
if __name__=='__main__':unittest.main()
