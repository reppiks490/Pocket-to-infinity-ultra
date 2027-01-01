import csv,io,json,zipfile,unittest,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
from poly_xlsx import generate
from poly_csv import export
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
class Test(unittest.TestCase):
 def check(self,a,n):
  raw=json.dumps(a).encode();b=generate(raw);self.assertEqual(b,generate(raw))
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   self.assertIsNone(z.testzip());m=json.loads(z.read('MANIFEST.json'));self.assertEqual(len(m['parts']),n)
   expected=list(csv.reader(io.StringIO(export(a),newline='')));self.assertEqual(z.read('poly.csv'),export(a).encode());got=[]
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
  from fractions import Fraction as F
  a={'points':[dict(x=str(F(i,7)),y=str(F(i,7)**11)) for i in range(12)],'queries':[str(F(i,42)) for i in range(64)]}
  m=self.check(a,1);self.assertEqual(m['data_rows'],96);self.assertEqual(m['columns'],13)
 def test_invalid(self):
  a={'points':[{'x':'💡,\r\n"','y':None},{'x':'-0','y':'0'},{'x':'1','y':'2'}],'queries':['1/2']};self.check(a,1)
  for raw in (b'{}',b'x'*65537,b'{"points":[{"x":"_x0041_","y":"1"},{}],"queries":[]}'):
   with self.assertRaises(ValueError):generate(raw)
if __name__=='__main__':unittest.main()
