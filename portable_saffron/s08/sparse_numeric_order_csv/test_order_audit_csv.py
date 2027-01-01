import unittest,json
from pathlib import Path
from order_audit_csv import export,read_rows
class Tests(unittest.TestCase):
 def test_sample(self):
    a=json.loads(Path('example.json').read_text());s=export(a);r=read_rows(s);self.assertEqual(len(r),35)
    m={x['field']:x['detail'] for x in r if x['kind']=='summary'}
    self.assertEqual((m['observed_pairs'],m['declared_pairs'],m['full_greater']), (6,28,None))
    self.assertEqual([x['observed_index'] for x in r if x['kind']=='sorted'],[7,2,3,0])
    self.assertTrue(all(x['full_index'] is None for x in r if x['kind']=='sorted'))
 def test_max(self):
    a={'positions':[{'value':str(i)} for i in range(128,0,-1)]};r=read_rows(export(a))
    self.assertEqual(len(r),279);self.assertEqual(sum(x['kind']=='sorted' for x in r),128)
    self.assertEqual(next(x['detail'] for x in r if x['field']=='full_greater'),8128)
 def test_raw(self):
    a={'positions':[{'value':'=x,"é"\r\n😀'}, {},{'value':'0'}]};s=export(a);r=read_rows(s)
    self.assertEqual(next(x['raw'] for x in r if x['kind']=='position'),a['positions'][0]['value']);self.assertTrue(s.isascii())
    with self.assertRaises(ValueError):export({'positions':[{'value':'x'*4096}]})
    for b in ('bad\r\n',s+'null\r\n',s.replace('null','NaN',1)):
      with self.assertRaises(ValueError):read_rows(b)
