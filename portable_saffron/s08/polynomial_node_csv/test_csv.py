import csv,io,unittest
from poly_csv import export
class Test(unittest.TestCase):
 def rows(self,d):return list(csv.DictReader(io.StringIO(export(d),newline='')))
 def test_sparse(self):
  r=self.rows({'points':[{'x':'0','y':'0'},{'x':'1','y':None},{'x':'2','y':'4'},{}],'queries':['1','3']})
  q=[x for x in r if x['kind']=='query'];self.assertEqual([(x['scope'],x['y'],x['status']) for x in q],[('known_subset','2','interpolated'),('known_subset','','outside_declared_nodes')])
  self.assertIn(('null','json:null'),[(x['y_state'],x['y_raw'])for x in r])
 def test_no_known(self):
  q=[x for x in self.rows({'points':[{}, {'x':'0','y':'0'}],'queries':['1/2']}) if x['kind']=='query'];self.assertEqual(len(q),1);self.assertEqual((q[0]['x_raw'],q[0]['y'],q[0]['status']),('json:"1/2"','','unavailable'))
 def test_max(self):
  d={'points':[{'x':str(i),'y':str(i**11)} for i in range(12)],'queries':['1/2']*64}
  r=self.rows(d);q=[x for x in r if x['kind']=='query'];self.assertEqual(len(q),64);self.assertTrue(all(x['y']=='1/2048' and x['scope']=='complete' for x in q));self.assertEqual(len([x for x in r if x['kind']=='coefficient']),12)
 def test_literal(self):
  r=self.rows({'points':[{'x':'-0','y':'0'},{'x':'1','y':'💡,\r\n"'}],'queries':['0']});self.assertTrue(any(x['y_raw']=='json:"💡,\\r\\n\\""'for x in r))
  with self.assertRaises(ValueError):export({'points':[{}]*13,'queries':[]})
