import csv,io,json,unittest
from pathlib import Path
from fit_csv import export,verify
def rows(d):return list(csv.DictReader(io.StringIO(export(d),newline='')))
class Test(unittest.TestCase):
 def test_sample(self):
  d=json.loads(Path('example.json').read_text());r=rows(d);a=[v for v in r if v['kind']=='pair'];self.assertEqual(len(a),5);self.assertEqual(a[1]['residual'],'exact:0');self.assertEqual(a[2]['residual'],'');self.assertEqual(a[2]['x_state'],'null');self.assertEqual(a[3]['role'],'check');self.assertEqual(a[4]['y_state'],'invalid')
 def test_raw(self):
  d=dict(rows=[dict(role='fit',x='=raw,\r\n🐍',y=-0.0),dict(role='check',y=None)],tolerance='0');a=[v for v in rows(d) if v['kind']=='pair'];self.assertEqual(json.loads(a[0]['x_raw'][5:]),'=raw,\r\n🐍');self.assertEqual(a[0]['y_raw'],'json:-0.0');self.assertEqual(a[1]['x_raw'],'');self.assertEqual(a[1]['y_raw'],'json:null');self.assertEqual(a[0]['fitted'],'')
 def test_replay(self):
  d=json.loads(Path('example.json').read_text());b=export(d);self.assertTrue(verify(d,b))
  for bad in [b.replace('exact:0','exact:9',1),b.replace('\r\n','\n')]:
   with self.assertRaises(ValueError):verify(d,bad)
 def test_schema(self):
  with self.assertRaises(ValueError):export(dict(rows=[{}],tolerance='0'))
if __name__=='__main__':unittest.main()
