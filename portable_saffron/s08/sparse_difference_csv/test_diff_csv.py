import unittest,json
from pathlib import Path
from diff_csv import export,read_rows,FIELDS
def cfg(items,k=1):return {'items':items,'order':k,'places':0,'mode':'half_even'}
class Tests(unittest.TestCase):
 def test_sample(self):
  r=read_rows(export(json.loads(Path('example.json').read_text())));cells={x['id']:x for x in r if x['kind']=='cell'}
  self.assertEqual(len(r),46);self.assertEqual(cells['2:0']['early_minus_exact'],'-49/25');self.assertIsNone(cells['1:2']['exact']);self.assertEqual(cells['0:3']['source_state'],'absent');self.assertEqual(cells['1:4']['exact'],'0')
 def test_max(self):
  r=read_rows(export(cfg([{'id':str(i),'value':str(i)} for i in range(64)],8)));self.assertEqual(len(r),561);self.assertEqual(len(FIELDS),20);self.assertEqual(r[-1]['id'],'8:55');self.assertEqual(r[-1]['end_id'],'63')
 def test_literal(self):
  r=read_rows(export(cfg([{'id':'a','value':'=1+1,🧪\r\n'},{'id':'b','value':'0'}])));c=next(x for x in r if x['kind']=='cell' and x['id']=='0:0');self.assertEqual(json.loads(c['raw_json']),'=1+1,🧪\r\n');self.assertEqual(c['source_state'],'invalid');self.assertIsNone(c['exact'])
 def test_refusal(self):
  with self.assertRaises(ValueError):export(cfg([{'id':'a','value':'x'*4096},{'id':'b'}]))
  with self.assertRaises(ValueError):read_rows('wrong\r\n')
if __name__=='__main__':unittest.main()
