import csv,io,json,zipfile,unittest,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
from sequence_xlsx import generate
from sequence_csv import export
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
class Test(unittest.TestCase):
 def check(self,a,n):
  raw=json.dumps(a).encode();b=generate(raw);self.assertEqual(b,generate(raw))
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   self.assertIsNone(z.testzip());m=json.loads(z.read('MANIFEST.json'));self.assertEqual(len(m['parts']),n)
   expected=list(csv.reader(io.StringIO(export(a),newline='')));self.assertEqual(z.read('sequence.csv'),export(a).encode());got=[]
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


  O=10**18
  a=dict(left_count=32,right_count=32,left={str(i):str(O+i)for i in range(32)},right={str(i):str((-1)**i)for i in range(32)})
  m=self.check(a,2);self.assertEqual(m['data_rows'],128);self.assertEqual(m['columns'],12);self.assertEqual([p['data_rows']for p in m['parts']],[127,1])
 def test_invalid(self):
  a=dict(left_count=4,right_count=1,left={'0':'💡,\r\n"','1':None,'2':False},right={'0':'-1'});self.check(a,1)
  for raw in (b'{}',b'x'*65537,b'{"left_count":1,"right_count":1,"left":{"0":"_x0041_"},"right":{}}'):
   with self.assertRaises(ValueError):generate(raw)
if __name__=='__main__':unittest.main()
