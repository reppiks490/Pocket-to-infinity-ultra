import csv,io,unittest
from rect_csv import export
class Test(unittest.TestCase):
 def rows(self,d):return list(csv.DictReader(io.StringIO(export(d),newline='')))
 def test_sparse(self):
  d={'rectangles':[dict(id='a',x0='0',y0='0',x1='1',y1='1'),dict(id='b',x0='2',y0=None,x1='3')]};r=self.rows(d)
  self.assertTrue(any(x['state']=='null'and x['raw']=='json:null'for x in r));self.assertTrue(any(x['state']=='absent'for x in r));self.assertTrue(any(x['kind']=='rectangle' and x['scope']=='known_subset' and x['area']=='1'for x in r))
 def test_complete(self):
  d={'rectangles':[dict(id='a',x0='0',y0='0',x1='2',y1='2'),dict(id='b',x0='1',y0='1',x1='3',y1='3')]};r=self.rows(d);s={x['metric']:x['metric_value']for x in r if x['scope']=='complete'};self.assertEqual(s['union_area'],'7');self.assertEqual(s['overlap_area'],'1');self.assertEqual(s['box_area'],'9')
 def test_max(self):
  d={'rectangles':[dict(id=f'r{i}',x0='0',y0='0',x1='1/3',y1='2/3')for i in range(32)]};r=self.rows(d);self.assertEqual(len(r),210);self.assertEqual(len([x for x in r if x['kind']=='coordinate']),128);self.assertTrue(any(x['depth']=='32'and x['area']=='2/9'for x in r))
 def test_literal(self):
  d={'rectangles':[dict(id='a',x0='💡,\r\n"',y0='0',x1='1',y1='1'),dict(id='b',x0='0',y0='0',x1='0',y1='1')]};r=self.rows(d);self.assertTrue(any(x['raw']=='json:"💡,\\r\\n\\""'for x in r));self.assertTrue(any(x['status']=='invalid_extent'for x in r));self.assertFalse(any(x['kind']=='depth'for x in r))
  with self.assertRaises(ValueError):export({'rectangles':[dict(id=f'r{i}')for i in range(33)]})
