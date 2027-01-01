import unittest
from sparse_bernstein import sparse
class Test(unittest.TestCase):
 def test_states(self):
  d={'coefficients':[{'value':'0'},{},{'value':None},{'value':' '},{'value':False},{'value':'1'}],'degree':5,'queries':['0','1/2','1'],'places':2}
  r=sparse(d);self.assertEqual(r['counts'],{'absent':1,'null':1,'blank':1,'invalid':1,'observed':2});self.assertEqual(r['coverage'],'1/3');self.assertIsNone(r['global_bounds']);self.assertEqual(r['queries'][0]['full_value'],'0');self.assertIsNone(r['queries'][1]['full_value']);self.assertEqual(r['queries'][2]['known_contribution'],'1')
 def test_complete(self):
  d={'coefficients':[{'value':'0'},{'value':'1'},{'value':'-1'}],'degree':3,'queries':['1/2'],'places':2}
  r=sparse(d);self.assertTrue(r['complete']);self.assertEqual(r['queries'][0]['full_value'],'1/4');self.assertEqual(len(r['bernstein']),4);self.assertEqual(r['degree_padding'],1)
 def test_missing_constant(self):
  r=sparse({'coefficients':[{}, {'value':'1'}],'degree':1,'queries':['0','1'],'places':0});self.assertIsNone(r['queries'][0]['full_value']);self.assertEqual(r['queries'][0]['required_observed'],0)
 def test_max(self):
  r=sparse({'coefficients':[{'value':'0'}]*13,'degree':12,'queries':[f'{i}/63' for i in range(64)],'places':40});self.assertEqual(r['subdivision_bounds'],['0','0']);self.assertEqual(len(r['queries']),64)
 def test_refusals(self):
  base={'coefficients':[{}],'degree':0,'queries':['0'],'places':1}
  for d in [dict(base,coefficients=[]),dict(base,coefficients=[{'other':0}]),dict(base,degree=13),dict(base,places=True),dict(base,queries=['2'])]:
   with self.assertRaises(ValueError):sparse(d)
