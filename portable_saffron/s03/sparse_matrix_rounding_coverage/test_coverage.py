import unittest
from matrix_coverage import audit
class Test(unittest.TestCase):
 def test_sparse(self):
  d={'columns':2,'rows':[{'0':'0','1':None},{'1':'1/2'}],'row_targets':['0','1'],'column_targets':['0','1']};a=audit(d);self.assertEqual(a['coverage'],'1/2');self.assertEqual(a['row_coverage'][0]['known_total'],'0');self.assertIsNone(a['row_coverage'][0]['exact_total']);self.assertIsNone(a['full']);self.assertEqual(a['cells'][1][0]['state'],'absent')
 def test_types(self):
  d={'columns':4,'rows':[{'0':True,'1':' ','2':'💡','3':'0'}],'row_targets':['0'],'column_targets':['0']*4};a=audit(d);self.assertEqual([c['state']for c in a['cells'][0]],['invalid','blank','invalid','observed']);self.assertEqual(a['known_total'],'0');self.assertIsNone(a['exact_total'])
 def test_full(self):
  d={'columns':2,'rows':[{'0':'1/2','1':'1/2'},{'0':'1/2','1':'0'}],'row_targets':['1','1'],'column_targets':['1','1']};a=audit(d);self.assertEqual(a['full']['rounded'],[['0','1'],['1','0']]);self.assertEqual(a['status'],'feasible')
  d['rows']=[{'0':'1/2','1':'0'},{'0':'0','1':'1/2'}];d['row_targets']=['1','0'];d['column_targets']=['0','1'];a=audit(d);self.assertEqual(a['status'],'infeasible');self.assertIsNone(a['full']['rounded'])
 def test_bounds(self):
  d={'columns':8,'rows':[{str(i):'0' for i in range(8)} for _ in range(8)],'row_targets':['0']*8,'column_targets':['0']*8};a=audit(d);self.assertEqual(a['observed'],64);self.assertEqual(a['exact_total'],'0')
  for z in ({**d,'columns':9},{**d,'rows':[{'8':'0'}]*8},{**d,'row_targets':['1']*8}):
   with self.assertRaises(ValueError):audit(z)
