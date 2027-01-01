import csv,io,json,zipfile,unittest,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
from allocation_xlsx import generate
from allocation_csv import export
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def sha(b):return hashlib.sha256(b).hexdigest()
class Test(unittest.TestCase):
 def check(self,a,parts):
  raw=json.dumps(a).encode();b=generate(raw);self.assertEqual(b,generate(raw))
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   self.assertIsNone(z.testzip());m=json.loads(z.read('MANIFEST.json'));self.assertEqual(m['input_sha256'],sha(raw));self.assertEqual(sha(z.read('allocation.csv')),m['csv_sha256'])
   expected=list(csv.reader(io.StringIO(export(a),newline='')));self.assertEqual(export(a).encode(),z.read('allocation.csv'));got=[];self.assertEqual(len(m['parts']),parts)
   for p in m['parts']:
    w=z.read(p['file']);self.assertEqual(sha(w),p['sha256'])
    with zipfile.ZipFile(io.BytesIO(w)) as part:
     self.assertIsNone(part.testzip())
     for sheet in ('sheet1','sheet2'):
      root=ET.fromstring(part.read(f'xl/worksheets/{sheet}.xml'));self.assertFalse(root.findall('.//x:f',NS))
      vals=[]
      for row in root.findall('.//x:row',NS):
       cells=row.findall('x:c',NS);self.assertTrue(all(c.get('t')=='inlineStr' for c in cells));vals.append([c.findtext('x:is/x:t',default='',namespaces=NS) for c in cells])
      if sheet=='sheet1':self.assertEqual(vals[0],expected[0]);got.extend(vals[1:])
      else:self.assertTrue(all(v=='text' for row in vals for v in row))
   self.assertEqual(got,expected[1:]);return m
 def test_sample(self):self.check(json.loads(Path('example.json').read_text()),1)
 def test_max(self):
  a=dict(plan=dict(total=2500,rows=[dict(id=f'R{i:03}',weight=i+1,minimum=0,maximum=10) for i in range(500)]),observations=[dict(id=f'R{i:03}',delivered=i%11) for i in range(500)])
  m=self.check(a,5);self.assertEqual(m['data_rows'],518);self.assertEqual(m['parts'][-1]['data_rows'],10)
 def test_long_metadata(self):
  from literal_allocation_xlsx import build
  from literal_typed_xlsx import build as old
  arg={'rows':[[{'type':'text','value':'x'*4096}]]}
  with self.assertRaises(ValueError):old(arg)
  self.assertTrue(build(arg)['xlsx_base64'])
  with self.assertRaises(ValueError):build({'rows':[[{'type':'text','value':'x'*4097}]]})
 def test_bad(self):
  a=json.loads(Path('example.json').read_text());a['observations'][0]['delivered']='_x0041_'
  for raw in [b'{}',json.dumps(a).encode(),b'x'*500001]:
   with self.assertRaises(ValueError):generate(raw)
if __name__=='__main__':unittest.main()
