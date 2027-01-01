import csv,io,json,zipfile,unittest,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
from cdf_xlsx import generate
from cdf_csv import export
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
class Test(unittest.TestCase):
 def check(self,a,n):
  raw=json.dumps(a).encode();b=generate(raw);self.assertEqual(b,generate(raw))
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   self.assertIsNone(z.testzip());m=json.loads(z.read('MANIFEST.json'));self.assertEqual(len(m['parts']),n)
   expected=list(csv.reader(io.StringIO(export(a),newline='')));self.assertEqual(z.read('cdf.csv'),export(a).encode());got=[]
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
  a=dict(items=[dict(id='r'+str(i),point=str(i),a='1' if i==0 else '0',b='1' if i==63 else '0') for i in range(64)],places=3,mode='half_up')
  m=self.check(a,2);self.assertEqual(m['data_rows'],157);self.assertEqual(m['columns'],22);self.assertEqual([p['data_rows'] for p in m['parts']],[127,30]);self.assertEqual(m['csv_sha256'],'c2dd749ffde604c90c9c1a4b850c56a9b961e8985a490e2c7e31b0b145ca4ab8')
 def test_invalid(self):
  a=dict(items=[dict(id='a',point='0',a='💡,\r\n'),dict(id='b',point='1',a=None),dict(id='c',point='2')],places=0,mode='half_even');self.check(a,1)
  for raw in (b'{}',b'x'*65537,json.dumps(dict(items=[dict(id='a',point='0',a='_x0041_')],places=0,mode='half_even')).encode(),json.dumps(dict(items=[dict(id='a',point='0',a='x'*4095)],places=0,mode='half_even')).encode()):
   with self.assertRaises(ValueError):generate(raw)
if __name__=='__main__':unittest.main()
