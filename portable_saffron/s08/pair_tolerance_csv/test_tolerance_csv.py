import unittest,json
from pathlib import Path
from tolerance_csv import export,read_rows,FIELDS
class Test(unittest.TestCase):
 def test_sample(self):
  r=read_rows(export(json.loads(Path('example.json').read_text())));self.assertEqual(len(r),39);self.assertEqual(len(FIELDS),30)
  p=[x for x in r if x['kind']=='pair'];self.assertEqual(p[5]['decision_effect'],'apparent_false_pass');self.assertEqual(p[6]['decision_effect'],'apparent_false_fail');self.assertIsNone(p[0]['within']);self.assertTrue(p[4]['within'])
 def test_max(self):
  d={'pairs':[{'reference':'1/3','candidate':'1/3'}]*128,'absolute':'0','relative':'0','places':40,'mode':'half_up'}
  r=read_rows(export(d));self.assertEqual(len(r),158);self.assertTrue(all(x['display_reference']=='0.'+'3'*40 for x in r if x['kind']=='pair'))
 def test_raw(self):
  a={'pairs':[{'reference':'=x,"é"\r\n😀','candidate':'0'},{}],'absolute':'0','relative':'0','places':1,'mode':'half_even'};s=export(a);r=read_rows(s)
  self.assertEqual(next(x['ref_raw'] for x in r if x['kind']=='pair'),a['pairs'][0]['reference']);self.assertTrue(s.isascii())
  with self.assertRaises(ValueError):export(dict(a,pairs=[{'reference':'x'*4096}]))
  for b in ('bad\r\n',s+'null\r\n',s.replace('null','NaN',1)):
   with self.assertRaises(ValueError):read_rows(b)
