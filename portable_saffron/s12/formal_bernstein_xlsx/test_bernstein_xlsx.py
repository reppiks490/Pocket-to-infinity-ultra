import csv,io,json,zipfile,unittest,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
from bernstein_xlsx import generate
from bernstein_csv import export
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
class Test(unittest.TestCase):
 def check(self,a,n):
  raw=json.dumps(a).encode();b=generate(raw);self.assertEqual(b,generate(raw))
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   self.assertIsNone(z.testzip());m=json.loads(z.read('MANIFEST.json'));self.assertEqual(len(m['parts']),n)
   expected=list(csv.reader(io.StringIO(export(a),newline='')));self.assertEqual(z.read('bernstein.csv'),export(a).encode());got=[]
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
  d=dict(coefficients=[{'value':'1/999999999999'}]*13,degree=12,queries=[f'{i}/63' for i in range(64)],places=40)
  m=self.check(d,1);self.assertEqual(m['data_rows'],107);self.assertEqual(m['columns'],26);self.assertEqual(m['csv_sha256'],'7d1f3c558d676b060804638a9895b28ea4197e5e79fb33e5b23b1f23416427a5')
 def test_sparse_max(self):
  pool=[{}, {'value':None},{'value':' '},{'value':False},{'value':'=x,"é"\r\n😀'},{'value':'1/3'}]
  d=dict(coefficients=[{'value':'0'}]+pool*2,degree=12,queries=[f'{i}/63' for i in range(64)],places=40)
  m=self.check(d,1);self.assertEqual(m['csv_sha256'],'9b5bfd6748f2b0c26ab20c0d98bd8e020f70c54193c795910a75c56a67fbebd7')
 def test_invalid(self):
  def make(v):return dict(coefficients=[{'value':v}],degree=0,queries=['0'],places=2)
  self.check(make("💡,\r\n"),1)
  for raw in (b"{}",b"x"*65537,json.dumps(make("_x0041_")).encode(),json.dumps(make("x"*4095)).encode()):
   with self.assertRaises(ValueError):generate(raw)
if __name__=="__main__":unittest.main()
