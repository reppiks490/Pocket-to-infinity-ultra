import unittest,json
from pathlib import Path
from decimal_csv import export,read_rows,FIELDS
class Tests(unittest.TestCase):
 def test_sample(self):
    a=json.loads(Path('example.json').read_text());r=read_rows(export(a));self.assertEqual(len(r),29)
    x=[x for x in r if x['kind']=='position'];self.assertEqual(x[4]['display'],'0.00');self.assertIsNone(x[0]['display']);self.assertEqual(x[5]['error'],'-1/300')
    self.assertEqual(next(v['detail'] for v in r if v['field']=='full_exact_count'),None)
 def test_max(self):
    a={'positions':[{'value':'1/549755813888'}]*128,'places':40,'mode':'half_up'};r=read_rows(export(a));self.assertEqual(len(r),148);self.assertEqual(len(FIELDS),23)
    self.assertTrue(all(x['display']=='0.0000000000018189894035458564758300781250' for x in r if x['kind']=='position'))
 def test_raw(self):
    a={'positions':[{'value':'=x,"é"\r\n😀'}, {},{'value':'0'}],'places':2,'mode':'half_even'};s=export(a);r=read_rows(s)
    self.assertEqual(next(x['raw'] for x in r if x['kind']=='position'),a['positions'][0]['value']);self.assertTrue(s.isascii())
    with self.assertRaises(ValueError):export({'positions':[{'value':'x'*4096}],'places':2,'mode':'half_even'})
    for b in ('bad\r\n',s+'null\r\n',s.replace('null','NaN',1)):
      with self.assertRaises(ValueError):read_rows(b)
