import csv,io,json,zipfile,unittest,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
from radix_xlsx import generate
from radix_csv import export
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
class Test(unittest.TestCase):
 def check(self,a,n):
  raw=json.dumps(a).encode();b=generate(raw);self.assertEqual(b,generate(raw))
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   self.assertIsNone(z.testzip());m=json.loads(z.read('MANIFEST.json'));self.assertEqual(len(m['parts']),n)
   expected=list(csv.reader(io.StringIO(export(a),newline='')));self.assertEqual(z.read('radix.csv'),export(a).encode());got=[]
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




  a=dict(rows=[dict(id=str(i),value='-1/131'if i%2 else '1/131')for i in range(64)],base=10,max_digits=128,places=2,mode='half_even')
  m=self.check(a,2);self.assertEqual(m['data_rows'],208);self.assertEqual(m['columns'],16);self.assertEqual([p['data_rows']for p in m['parts']],[127,81])
 def test_invalid(self):
  a=dict(rows=[dict(id='a',value='💡,\r\n"'),dict(id='b',value=None),dict(id='c',value='-0'),dict(id='d')],base=10,max_digits=5,places=2,mode='half_even');self.check(a,1)
  for raw in (b'{}',b'x'*65537,json.dumps({**a,'rows':[{'id':'a','value':'_x0041_'}]}).encode()):
   with self.assertRaises(ValueError):generate(raw)
if __name__=='__main__':unittest.main()
