import unittest,json
from pathlib import Path
from finite_period_csv import export,read_rows
class Tests(unittest.TestCase):
 def test_sample(self):
    a=json.loads(Path('example.json').read_text());s=export(a);r=read_rows(s);self.assertEqual(len(r),25)
    x=next(x for x in r if x['period']==2);self.assertEqual(x['status'],'disproven');self.assertEqual(x['direct_mismatches'],1)
    self.assertEqual(x['witnesses'],[dict(residue=0,first=0,conflict=4)])
 def test_max(self):
    a={'positions':[{'value':'0'}]*128,'periods':list(range(1,65))};r=read_rows(export(a))
    self.assertEqual(len(r),204);self.assertEqual(sum(x['kind']=='candidate' for x in r),64)
    b={'positions':[{'value':str(i//64)} for i in range(128)],'periods':[64]};x=next(x for x in read_rows(export(b)) if x['kind']=='candidate')
    self.assertEqual(len(x['witnesses']),64);self.assertEqual(x['direct_mismatches'],64)
 def test_raw(self):
    a={'positions':[{'value':'=x,"é"\r\n😀'}, {},{'value':'0'}],'periods':[1]};s=export(a);r=read_rows(s)
    self.assertEqual(next(x['raw'] for x in r if x['kind']=='position'),a['positions'][0]['value']);self.assertTrue(s.isascii())
    with self.assertRaises(ValueError):export({'positions':[{'value':'x'*4096},{}],'periods':[1]})
    for b in ('bad\r\n',s+'null\r\n',s.replace('null','NaN',1)):
      with self.assertRaises(ValueError):read_rows(b)
