import csv,io,json,zipfile,unittest,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
from bin_xlsx import generate
from bin_csv import export
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
class Test(unittest.TestCase):
 def check(self,a,n):
  raw=json.dumps(a).encode();b=generate(raw);self.assertEqual(b,generate(raw))
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   self.assertIsNone(z.testzip());m=json.loads(z.read('MANIFEST.json'));self.assertEqual(len(m['parts']),n)
   expected=list(csv.reader(io.StringIO(export(a),newline='')));self.assertEqual(z.read('bins.csv'),export(a).encode());got=[]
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
  a={"grid":{"mode":"uniform","lower":"0","upper":"1/1000","bins":64,"places":2},"items":[{"id":str(i),"value":str(i)+"/64000","weight":"1"} for i in range(64)]}
  m=self.check(a,2);self.assertEqual(m["data_rows"],153);self.assertEqual(m["columns"],18);self.assertEqual([p["data_rows"] for p in m["parts"]],[127,26])
 def test_invalid(self):
  a={"grid":{"mode":"explicit","edges":["0","1"]},"items":[{"id":"a","value":"💡,\r\n","weight":None},{"id":"b","value":"0","weight":"0"},{"id":"c"}]};self.check(a,1)
  for raw in (b'{}',b'x'*65537,json.dumps({**a,'items':[{"id":"a","value":"_x0041_"}]}).encode(),json.dumps({**a,'items':[{"id":"a","value":"x"*4095}]}).encode()):
   with self.assertRaises(ValueError):generate(raw)
if __name__=='__main__':unittest.main()
