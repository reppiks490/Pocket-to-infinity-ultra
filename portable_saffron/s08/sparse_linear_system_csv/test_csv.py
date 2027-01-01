import unittest,csv,io,json
from pathlib import Path
from system_csv import export,verify
def rows(d):return list(csv.DictReader(io.StringIO(export(d),newline='')))
class Test(unittest.TestCase):
 def test_partial(self):
  d=json.loads(Path('example.json').read_text());a=rows(d);cells=[v for v in a if v['kind']=='cell'];self.assertEqual(len(cells),9);self.assertEqual(cells[3]['state'],'absent');self.assertEqual(cells[3]['exact'],'');self.assertEqual(cells[1]['exact'],'exact:0');self.assertEqual([v['exact'] for v in a if v['kind']=='particular'],['exact:2','exact:0'])
 def test_raw(self):
  d=dict(columns=2,equations=[dict(coefficients={'0':'🐍=,\r\n','1':-0.0},rhs=None)]);a=[v for v in rows(d) if v['kind']=='cell'];self.assertEqual(json.loads(a[0]['raw'][5:]),'🐍=,\r\n');self.assertEqual(a[1]['raw'],'json:-0.0');self.assertEqual(a[2]['raw'],'json:null');self.assertFalse(any(v['kind']=='particular' for v in rows(d)))
 def test_witness(self):
  d=dict(columns=1,equations=[dict(coefficients={'0':'1'},rhs='1'),dict(coefficients={}),dict(coefficients={'0':'1'},rhs='2')]);w=[v for v in rows(d) if v['kind']=='contradiction'];self.assertEqual([v['row'] for v in w],['exact:0','exact:2']);self.assertEqual([v['exact'] for v in w],['exact:-1','exact:1'])
 def test_replay(self):
  d=json.loads(Path('example.json').read_text());b=export(d);self.assertTrue(verify(d,b))
  for bad in [b.replace('exact:0','exact:9',1),b.replace('\r\n','\n')]:
   with self.assertRaises(ValueError):verify(d,bad)
  with self.assertRaises(ValueError):export(dict(columns=0,equations=[]))
if __name__=='__main__':unittest.main()
