import csv,io,unittest
from matrix_csv import export
class Test(unittest.TestCase):
 def rows(self,d):return list(csv.DictReader(io.StringIO(export(d),newline='')))
 def test_sparse(self):
  d={'columns':2,'rows':[{'0':'0','1':None},{'1':'1/2'}],'row_targets':['0','1'],'column_targets':['0','1']};r=self.rows(d)
  self.assertTrue(any(x['state']=='observed' and x['exact']=='0'for x in r));self.assertTrue(any(x['state']=='null' and x['raw']=='json:null'for x in r));self.assertTrue(any(x['state']=='absent' and x['raw']==''for x in r));self.assertTrue(all(x['rounded']==''for x in r))
 def test_feasible(self):
  d={'columns':2,'rows':[{'0':'1/2','1':'1/2'},{'0':'1/2','1':'0'}],'row_targets':['1','1'],'column_targets':['1','1']};r=self.rows(d);c=[x for x in r if x['kind']=='cell'];self.assertEqual([x['rounded']for x in c],['0','1','1','0']);self.assertEqual([x['error'] for x in c],['-1/2','1/2','1/2','0'])
 def test_infeasible(self):
  d={'columns':2,'rows':[{'0':'1/2','1':'0'},{'0':'0','1':'1/2'}],'row_targets':['1','0'],'column_targets':['0','1']};r=self.rows(d);self.assertEqual(r[0]['status'],'infeasible');self.assertTrue(all(x['rounded']==''for x in r))
 def test_max_literal(self):
  d={'columns':8,'rows':[{str(i):'1/2'for i in range(8)}for _ in range(8)],'row_targets':['4']*8,'column_targets':['4']*8};r=self.rows(d);self.assertEqual(len(r),81);self.assertEqual(r[0]['rounded'],'32')
  d['rows'][0]['0']='💡,\r\n"';self.assertTrue(any(x['raw']=='json:"💡,\\r\\n\\""'for x in self.rows(d)))
  with self.assertRaises(ValueError):export({**d,'columns':9})
