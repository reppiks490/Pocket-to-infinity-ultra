import csv,io,unittest
from count_csv import export
class Ledger(unittest.TestCase):
 def rows(self,d): return list(csv.DictReader(io.StringIO(export(d),newline='')))
 def test_sparse(self):
  r=self.rows({'left':[{'value':'0','count':'2'},{'value':'1','count':None},{'value':'2','count':'0'},{}],'right':[{'value':'0','count':'3'}]})
  self.assertIn(('known_subset','6'),[(x['scope'],x['count']) for x in r])
  self.assertIn(('null','json:null'),[(x['count_state'],x['count_raw']) for x in r])
  self.assertIn(('absent',''),[(x['count_state'],x['count_raw']) for x in r])
  self.assertIn(('observed','0'),[(x['count_state'],x['count']) for x in r])
 def test_max(self):
  d={'left':[{'value':str(i*32),'count':'1000000000000'} for i in range(32)],'right':[{'value':str(i),'count':'1000000000000'} for i in range(32)]}
  r=[x for x in self.rows(d) if x['kind']=='bin']
  self.assertEqual(len(r),1024);self.assertEqual(r[-1]['cumulative'],'1');self.assertEqual(r[0]['fraction'],'1/1024');self.assertEqual(r[0]['count'],'1000000000000000000000000')
  self.assertTrue(all(x['scope']=='complete' for x in r))
 def test_literal(self):
  r=self.rows({'left':[{'value':'💡,\r\n"','count':''}],'right':[{'value':'1','count':'0'}]})
  self.assertTrue(any(x['value_raw']=='json:"💡,\\r\\n\\""' for x in r))
  self.assertFalse(any(x['kind']=='bin' for x in r))
 def test_oversize(self):
  with self.assertRaises(ValueError):export({'left':[{}]*33,'right':[{}]})
