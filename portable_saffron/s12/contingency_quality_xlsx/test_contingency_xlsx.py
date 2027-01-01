import csv,io,json,zipfile,unittest,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
from contingency_xlsx import generate
from contingency_csv import export
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
class Test(unittest.TestCase):
 def check(self,a,n):
  raw=json.dumps(a).encode();b=generate(raw);self.assertEqual(b,generate(raw))
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   self.assertIsNone(z.testzip());m=json.loads(z.read('MANIFEST.json'));self.assertEqual(len(m['parts']),n)
   expected=list(csv.reader(io.StringIO(export(a),newline='')));self.assertEqual(z.read('contingency_quality.csv'),export(a).encode());got=[]
   for p in m['parts']:
    b=z.read(p['file']);self.assertEqual(hashlib.sha256(b).hexdigest(),p['sha256'])
    with zipfile.ZipFile(io.BytesIO(b)) as w:
     self.assertIsNone(w.testzip())
     for sheet in ('sheet1','sheet2'):
      root=ET.fromstring(w.read(f'xl/worksheets/{sheet}.xml'));self.assertFalse(root.findall('.//x:f',NS));rows=[]
      for row in root.findall('.//x:row',NS):
       cells=row.findall('x:c',NS);self.assertTrue(all(c.get('t')=='inlineStr' for c in cells));rows.append([c.findtext('x:is/x:t',default='',namespaces=NS) for c in cells])
      if sheet=='sheet1':self.assertEqual(rows[0],expected[0]);got+=rows[1:]
      else:self.assertTrue(all(v=='text' for row in rows for v in row))
   self.assertEqual(got,expected[1:]);return m
 def test_sample(self):self.check(json.loads(Path('example.json').read_text()),1)
 def test_max(self):
  d={'cells':[[{'value':999999999999}]*16 for _ in range(16)],'places':40,'mode':'half_up'}
  m=self.check(d,3);self.assertEqual(m['data_rows'],308);self.assertEqual(m['columns'],22);self.assertEqual(m['csv_sha256'],'b09814649fc8bd42acfaab1072af69f8227b64d728c5dfe3c922859f8c7ff9b9');self.assertEqual([p['data_rows'] for p in m['parts']],[127,127,54])
 def test_sparse_max(self):
  pool=[{'value':0},{'value':1},{'value':'=x,"é"\r\n😀'},{},{'value':None},{'value':' '},{'value':False}]
  d={'cells':[[pool[(i*16+j)%len(pool)] for j in range(16)] for i in range(16)],'places':2,'mode':'half_even'}
  m=self.check(d,3);self.assertEqual(m['csv_sha256'],'d9f485089b883f48cb1e2a101c14dadb43544e60ea12c7837acd5e687dd0afbe')
 def test_invalid(self):
  def make(v):return {'cells':[[{'value':v},{}],[{},{}]],'places':2,'mode':'half_even'}
  self.check(make("💡,\r\n"),1)
  for raw in (b"{}",b"x"*65537,json.dumps(make("_x0041_")).encode(),json.dumps(make("x"*4095)).encode()):
   with self.assertRaises(ValueError):generate(raw)
if __name__=="__main__":unittest.main()
