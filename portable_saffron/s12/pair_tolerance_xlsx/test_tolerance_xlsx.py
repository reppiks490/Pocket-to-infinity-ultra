import csv,io,json,zipfile,unittest,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
from tolerance_xlsx import generate
from tolerance_csv import export
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
class Test(unittest.TestCase):
 def check(self,a,n):
  raw=json.dumps(a).encode();b=generate(raw);self.assertEqual(b,generate(raw))
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   self.assertIsNone(z.testzip());m=json.loads(z.read('MANIFEST.json'));self.assertEqual(len(m['parts']),n)
   expected=list(csv.reader(io.StringIO(export(a),newline='')));self.assertEqual(z.read('pair_tolerance.csv'),export(a).encode());got=[]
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
  pool=[{'reference':'1/3','candidate':'1/3'},{'reference':'0','candidate':'0'},{'reference':'0','candidate':'0.010000000001'},{'reference':'0.049','candidate':'0.051'},{'reference':'=x,"é"\r\n😀','candidate':'0'},{},{'reference':None,'candidate':' '},{'reference':False,'candidate':'0'}]
  d={'pairs':[pool[i%len(pool)] for i in range(128)],'absolute':'0.01','relative':'0','places':40,'mode':'half_even'}
  m=self.check(d,2);self.assertEqual(m['data_rows'],158);self.assertEqual(m['columns'],30);self.assertEqual(m['csv_sha256'],'d332330fcc557532ad68b332cb437d603ee59f4db2c1f3bc9fa1391c1bd470ff');self.assertEqual([p['data_rows'] for p in m['parts']],[127,31])
 def test_display_decisions(self):
  d={'pairs':[{'reference':'0','candidate':'0.010000000001'},{'reference':'0.049','candidate':'0.051'}]*64,'absolute':'0.01','relative':'0','places':1,'mode':'half_even'}
  self.check(d,2)
 def test_invalid(self):
  def make(v):return {'pairs':[{'reference':v,'candidate':'0'},{}],'absolute':'0','relative':'0','places':2,'mode':'half_even'}
  self.check(make("💡,\r\n"),1)
  for raw in (b"{}",b"x"*65537,json.dumps(make("_x0041_")).encode(),json.dumps(make("x"*4095)).encode()):
   with self.assertRaises(ValueError):generate(raw)
if __name__=="__main__":unittest.main()
