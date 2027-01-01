import unittest,json
from pathlib import Path
from bernstein_csv import export,read_rows,FIELDS
class Test(unittest.TestCase):
 def test_sample(self):
  r=read_rows(export(json.loads(Path('example.json').read_text())));self.assertEqual(len(r),38);self.assertEqual(len(FIELDS),26)
  q=[x for x in r if x['kind']=='query'];self.assertEqual(q[0]['full_value'],'0');self.assertIsNone(q[1]['full_value']);self.assertTrue(all(x['exact_low'] is None for x in r if x['kind']=='bound'))
 def test_max(self):
  d={'coefficients':[{'value':'1/999999999999'}]*13,'degree':12,'queries':[f'{i}/63' for i in range(64)],'places':40}
  r=read_rows(export(d));self.assertEqual(len(r),107);self.assertEqual(sum(x['kind']=='query' for x in r),64);self.assertEqual(sum(x['kind']=='basis' for x in r),13);self.assertTrue(all(len(x['display_low'].split('.')[1])==40 for x in r if x['kind']=='bound'))
 def test_raw(self):
  a={'coefficients':[{'value':'=x,"é"\r\n😀'},{}],'degree':1,'queries':['0'],'places':2};s=export(a);r=read_rows(s)
  self.assertEqual(next(x['raw'] for x in r if x['kind']=='coefficient'),a['coefficients'][0]['value']);self.assertTrue(s.isascii())
  with self.assertRaises(ValueError):export(dict(a,coefficients=[{'value':'x'*4096}]))
  for b in ('bad\r\n',s+'null\r\n',s.replace('null','NaN',1)):
   with self.assertRaises(ValueError):read_rows(b)
