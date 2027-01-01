import csv,io,json,zipfile,unittest,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
from portable_xlsx import generate
from portable_csv import export
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
class Test(unittest.TestCase):
 def check(self,a):
  raw=json.dumps(a).encode();b=generate(raw);self.assertEqual(b,generate(raw))
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   self.assertIsNone(z.testzip());m=json.loads(z.read('MANIFEST.json'))
   expected=list(csv.reader(io.StringIO(export(a),newline='')))
   self.assertEqual(z.read('interval.csv'),export(a).encode());b=z.read('interval.xlsx')
   self.assertEqual(hashlib.sha256(b).hexdigest(),m['workbook_sha256'])
   with zipfile.ZipFile(io.BytesIO(b)) as w:
    self.assertIsNone(w.testzip())
    for sheet in ('sheet1','sheet2'):
     root=ET.fromstring(w.read(f'xl/worksheets/{sheet}.xml'));self.assertFalse(root.findall('.//x:f',NS));received=[]
     for row in root.findall('.//x:row',NS):
      cells=row.findall('x:c',NS);self.assertTrue(all(c.get('t')=='inlineStr' for c in cells));received.append([c.findtext('x:is/x:t',default='',namespaces=NS) for c in cells])
     if sheet=='sheet1':self.assertEqual(received,expected)
     else:self.assertTrue(all(v=='text' for row in received for v in row))
   return m
 def test_sample(self):self.check(json.loads(Path('example.json').read_text()))
 def test_max(self):
  a=dict(items=[dict(id=str(i),op='multiply',left=['0','100000000000000000000000000000000'],right=['1','1']) for i in range(64)],places=32)
  m=self.check(a);self.assertEqual((m['data_rows'],m['columns']),(83,17))
 def test_exact_count(self):
  a=dict(items=[dict(id="a",op="add",left=["0","9007199254740992"],right=["0","0"])],places=0)
  self.check(a)
  with zipfile.ZipFile(io.BytesIO(generate(json.dumps(a).encode()))) as z:
   with zipfile.ZipFile(io.BytesIO(z.read("interval.xlsx"))) as w:
    root=ET.fromstring(w.read("xl/worksheets/sheet1.xml"));cells=root.findall(".//x:row",NS)[-1].findall("x:c",NS)
    self.assertEqual(cells[14].findtext("x:is/x:t",namespaces=NS),'"9007199254740993"');self.assertEqual(cells[15].findtext("x:is/x:t",namespaces=NS),"null")
 def test_invalid(self):
  a=dict(items=[dict(id='a',op='add',left='💡,\r\n"'),dict(id='b',op='add',left=None),dict(id='c',op='divide',left=['0','0'],right=['0','1']),dict(id='d',op='add')],places=32);self.check(a)
  for raw in (b'{}',b'x'*65537,json.dumps({**a,'items':[{'id':'a','op':'add','left':'_x0041_'}]}).encode(),json.dumps({**a,'items':[{'id':'a','op':'add','left':'a'*4095}]}).encode()):
   with self.assertRaises(ValueError):generate(raw)
if __name__=='__main__':unittest.main()
