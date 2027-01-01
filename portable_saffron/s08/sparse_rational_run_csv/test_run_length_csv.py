import unittest,json
from pathlib import Path
from run_length_csv import export,read_rows
class Tests(unittest.TestCase):
 def test_sample(self):
    a=json.loads(Path('example.json').read_text());s=export(a);r=read_rows(s);self.assertEqual(len(r),32)
    m={x['field']:x['detail'] for x in r if x['kind']=='summary'}
    self.assertEqual((m['known_transitions'],m['full_transition_count'],m['coverage']), (1,None,'5/9'))
    self.assertEqual([x['start'] for x in r if x['kind']=='run'],[0,2,4,8]);self.assertEqual(s.count('\r\n'),33)
 def test_max(self):
    a={'positions':[{'value':str(i%2)} for i in range(256)]};r=read_rows(export(a))
    self.assertEqual(len(r),531);self.assertEqual(sum(x['kind']=='run' for x in r),256)
    self.assertEqual(next(x['detail'] for x in r if x['field']=='full_transition_count'),255)
 def test_raw(self):
    a={'positions':[{'value':'=x,"é"\r\n😀'}, {},{'value':'0'}]};s=export(a);r=read_rows(s)
    self.assertEqual(next(x['raw'] for x in r if x['kind']=='position'),a['positions'][0]['value']);self.assertTrue(s.isascii())
    with self.assertRaises(ValueError):export({'positions':[{'value':'x'*4096}]})
    for b in ('bad\r\n',s+'null\r\n',s.replace('null','NaN',1)):
      with self.assertRaises(ValueError):read_rows(b)
