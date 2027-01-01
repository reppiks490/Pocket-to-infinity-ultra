import csv,io,json,zipfile,unittest,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
from total_xlsx import generate
from total_csv import export
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
class Test(unittest.TestCase):
 def check(self,a,n):
  raw=json.dumps(a).encode();b=generate(raw);self.assertEqual(b,generate(raw))
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   self.assertIsNone(z.testzip());m=json.loads(z.read('MANIFEST.json'));self.assertEqual(len(m['parts']),n)
   expected=list(csv.reader(io.StringIO(export(a),newline='')));self.assertEqual(z.read('total.csv'),export(a).encode());got=[]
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
  ids=[str(i) for i in range(64)]
  a=dict(declared_ids=ids, records=[dict(id=i,value=dict(display='1' if int(i)%2==0 else '-1',places=0,mode='half_even')) for i in ids],total=dict(display='0',places=0,mode='half_even'))
  m=self.check(a,1);self.assertEqual(m['data_rows'],78);self.assertEqual(m['columns'],15);self.assertEqual(m['csv_sha256'],'f50b19c7068c07947028879fca5e34f60ec4dd496a6418baa2e5a12046a61c3c')
 def test_invalid(self):
  def make(v):return dict(declared_ids=['a','b','c'],records=[dict(id='a',value=v),dict(id='b',value=None)],total=dict(display='0',places=0,mode='half_even'))
  self.check(make('💡,\r\n'),1)
  for raw in (b'{}',b'x'*65537,json.dumps(make('_x0041_')).encode(),json.dumps(make('x'*4095)).encode()):
   with self.assertRaises(ValueError):generate(raw)
if __name__=='__main__':unittest.main()
