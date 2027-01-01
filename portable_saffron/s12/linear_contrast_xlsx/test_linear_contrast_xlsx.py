import csv,io,json,zipfile,unittest,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
from linear_contrast_xlsx import generate
from linear_contrast_csv import export
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
class Test(unittest.TestCase):
 def check(self,a,n):
  raw=json.dumps(a).encode();b=generate(raw);self.assertEqual(b,generate(raw))
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   self.assertIsNone(z.testzip());m=json.loads(z.read('MANIFEST.json'));self.assertEqual(len(m['parts']),n)
   expected=list(csv.reader(io.StringIO(export(a),newline='')));self.assertEqual(z.read('linear_contrast.csv'),export(a).encode());got=[[None]*len(expected[0]) for _ in expected[1:]]
   for p in m['parts']:
    b=z.read(p['file']);self.assertEqual(hashlib.sha256(b).hexdigest(),p['sha256'])
    with zipfile.ZipFile(io.BytesIO(b)) as w:
     self.assertIsNone(w.testzip())
     for sheet in ('sheet1','sheet2'):
      root=ET.fromstring(w.read(f'xl/worksheets/{sheet}.xml'));self.assertFalse(root.findall('.//x:f',NS));rows=[]
      for row in root.findall('.//x:row',NS):
       cells=row.findall('x:c',NS);self.assertTrue(all(c.get('t')=='inlineStr' for c in cells));rows.append([c.findtext('x:is/x:t',default='',namespaces=NS) for c in cells])
      if sheet=='sheet1':
       start=p['start_column']-1;end=start+p['columns'];self.assertEqual(rows[0],expected[0][start:end]);self.assertEqual(len(rows)-1,p['data_rows'])
       for i,row in enumerate(rows[1:]):
        dst=got[p['start_data_row']-1+i];self.assertTrue(all(v is None for v in dst[start:end]));dst[start:end]=row
      else:self.assertTrue(all(v=='text' for row in rows for v in row))
   self.assertEqual(got,expected[1:]);return m
 def test_sample(self):self.check(json.loads(Path('example.json').read_text()),2)
 def test_max(self):
  ids=["R"+str(i) for i in range(32)];d=dict(rows=[dict(id=i) for i in ids],contrasts=[dict(id="C"+str(i),weights=dict.fromkeys(ids,"0")) for i in range(16)],places=2,mode="half_even")
  m=self.check(d,10);self.assertEqual(m['data_rows'],568);self.assertEqual(m['columns'],45);self.assertEqual(m['csv_sha256'],'2cb65fa46a380a3af4c4f167fae8a263f375320662f4585f5f4f213e85e1964e');self.assertEqual([p['data_rows'] for p in m['parts']],[127]*8+[60]*2)
 def test_invalid(self):
  def make(v):return dict(rows=[dict(id="R",value=v)],contrasts=[dict(id="C",weights={"R":"1"})],places=2,mode="half_even")
  self.check(make("💡,\r\n"),2)
  for raw in (b"{}",b"x"*65537,json.dumps(make("_x0041_")).encode(),json.dumps(make("x"*4095)).encode()):
   with self.assertRaises(ValueError):generate(raw)
if __name__=="__main__":unittest.main()
