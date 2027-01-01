import unittest,json
from pathlib import Path
from contingency_csv import export,read_rows,FIELDS
class Test(unittest.TestCase):
 def test_sample(self):
  r=read_rows(export(json.loads(Path('example.json').read_text())));self.assertEqual(len(r),35);self.assertEqual(len(FIELDS),22)
  c=[x for x in r if x['kind']=='cell'];self.assertEqual(c[2]['count'],0);self.assertIsNone(c[0]['count']);self.assertTrue(all(x['expected'] is None for x in c));self.assertEqual(next(x['full_total'] for x in r if x['kind']=='column_margin' and x['index']==2),7)
 def test_max(self):
  d={'cells':[[{'value':999999999999}]*16]*16,'places':40,'mode':'half_up'}
  r=read_rows(export(d));self.assertEqual(len(r),308);self.assertTrue(all(x['display_expected']=='999999999999.'+'0'*40 for x in r if x['kind']=='cell'))
 def test_raw(self):
  a={'cells':[[{'value':'=x,"é"\r\n😀'},{}],[{'value':0}, {'value':1}]],'places':2,'mode':'half_even'};s=export(a);r=read_rows(s)
  self.assertEqual(next(x['raw'] for x in r if x['kind']=='cell'),a['cells'][0][0]['value']);self.assertTrue(s.isascii())
  with self.assertRaises(ValueError):export(dict(a,cells=[[{'value':'x'*4096},{}],[{},{}]]))
  for b in ('bad\r\n',s+'null\r\n',s.replace('null','NaN',1)):
   with self.assertRaises(ValueError):read_rows(b)
