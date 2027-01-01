import unittest,json
from pathlib import Path
from label_csv import export,read_rows,FIELDS
def r(i,d,p=0,m='half_even'):return {'id':i,'label':{'display':d,'places':p,'mode':m}}
class Tests(unittest.TestCase):
 def test_sample(self):
  rows=read_rows(export(json.loads(Path(__file__).with_name('sparse_label_csv_example.json').read_text())));self.assertEqual(len(rows),22)
  s={x['id']:x['detail'] for x in rows if x['kind']=='summary'};rec={x['id']:x for x in rows if x['kind']=='record'}
  self.assertEqual((s['observed_status'],s['complete_status']),('point','unknown'));self.assertTrue(rec['up']['lower_binding']);self.assertTrue(rec['even']['upper_binding']);self.assertIsNone(rec['absent']['upper_binding']);self.assertEqual(rec['null']['raw_json'],'null')
 def test_max(self):
  rows=read_rows(export({'items':[r(str(i),'0.00',2) for i in range(64)]}));self.assertEqual(len(rows),80);self.assertEqual(len(FIELDS),15);self.assertTrue(all(x['lower_binding'] and x['upper_binding'] for x in rows[16:]))
 def test_literal(self):
  rows=read_rows(export({'items':[{'id':'a','label':'=1+1,🧪\r\n'}]}));x=rows[-1];self.assertEqual(json.loads(x['raw_json']),'=1+1,🧪\r\n');self.assertEqual(x['state'],'invalid');self.assertIsNone(x['lower'])
 def test_refusal(self):
  with self.assertRaises(ValueError):export({'items':[{'id':'a','label':'x'*4096}]})
  with self.assertRaises(ValueError):read_rows('wrong\r\n')
if __name__=='__main__':unittest.main()
