import csv,io,unittest
from histogram_csv import export
class Test(unittest.TestCase):
 def rows(self,d):return list(csv.DictReader(io.StringIO(export(d),newline='')))
 def test_sparse(self):
  d={'categories':['a','b','c'],'left':{'a':'0','b':'2','c':None},'right':{'a':'1','b':'1'}};r=self.rows(d);b=[x for x in r if x['kind']=='category'];self.assertEqual(b[0]['left_count'],'0');self.assertEqual(b[0]['scope'],'known_subset');self.assertEqual(b[0]['share_difference'],'1/2');self.assertEqual(b[2]['left_raw'],'json:null');self.assertEqual(b[2]['right_state'],'absent');self.assertEqual(b[2]['right_share'],'')
 def test_complete(self):
  d={'categories':['a','b'],'left':{'a':'1','b':'3'},'right':{'a':'2','b':'6'}};r=self.rows(d);b=[x for x in r if x['kind']=='category'];self.assertTrue(all(x['scope']=='complete' and x['share_difference']=='0'for x in b));self.assertTrue(any(x['metric']=='raw_jaccard'and x['metric_value']=='1/2' for x in r))
 def test_max(self):
  k=[f'c{i}'for i in range(128)];r=self.rows({'categories':k,'left':{x:'1'for x in k},'right':{x:'2'for x in k}});self.assertEqual(len(r),148);self.assertEqual(len([x for x in r if x['kind']=='category']),128)
 def test_literal(self):
  d={'categories':['a','b'],'left':{'a':'💡,\r\n"','b':'0'},'right':{'b':'0'}};r=self.rows(d);self.assertTrue(any(x['left_raw']=='json:"💡,\\r\\n\\""'for x in r));self.assertEqual(r[0]['scope'],'insufficient_paired_counts');self.assertFalse(any(x['left_share']for x in r))
  with self.assertRaises(ValueError):export({**d,'categories':['a']*129})
