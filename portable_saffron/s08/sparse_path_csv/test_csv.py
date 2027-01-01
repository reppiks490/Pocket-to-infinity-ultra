import unittest,csv,io,json
from path_csv import export,verify
from pathlib import Path
def rows(d):return list(csv.DictReader(io.StringIO(export(d),newline='')))
class TestCSV(unittest.TestCase):
 def test_sample(self):
  d=json.loads(Path('example.json').read_text());r=rows(d);seg=[x for x in r if x['kind']=='segment'];self.assertEqual(len(seg),4);self.assertEqual([x['state'] for x in seg],['measured','unavailable','unavailable','measured']);self.assertEqual(seg[0]['lower'],'exact:5');self.assertEqual(seg[1]['lower'],'');self.assertEqual(next(x for x in r if x['id']=='complete_length')['value'],'json:null')
 def test_raw(self):
  d=dict(points=[dict(x='=1+1,\n🐍',y=0),dict(y=None)],digits=8,closed=False);r=[x for x in rows(d) if x['kind']=='vertex'];self.assertEqual(json.loads(r[0]['x_raw'][5:]),'=1+1,\n🐍');self.assertEqual(r[0]['x_state'],'invalid');self.assertEqual(r[1]['x_state'],'absent');self.assertEqual(r[1]['x_raw'],'');self.assertEqual(r[1]['y_raw'],'json:null')
 def test_replay(self):
  d=json.loads(Path('example.json').read_text());b=export(d);self.assertEqual(verify(d,b),True)
  for altered in [b.replace('exact:5','exact:6',1),b.replace('\r\n','\n')]:
   with self.assertRaises(ValueError):verify(d,altered)
 def test_schema(self):
  with self.assertRaises(ValueError):export(dict(points=[{}],digits=8,closed=False))
if __name__=='__main__':unittest.main()
