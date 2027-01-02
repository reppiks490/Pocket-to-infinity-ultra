import unittest,json
from pathlib import Path
from pairs_csv import export,read_rows
class Test(unittest.TestCase):
 def test_sample(self):
  a=json.loads(Path('example.json').read_text());s=export(a);self.assertEqual(s,export(a));r=read_rows(s);self.assertEqual(len(r),42)
  self.assertEqual([x['state'] for x in r if x['kind']=='category'],['observed','observed','absent','null','blank','invalid','observed'])
  self.assertTrue(all(x['full_value'] is None for x in r if x['kind']=='metric'))
 def test_max(self):
  a=dict(categories=[dict(id=f'C{i}',count=999999999999) for i in range(128)],places=40,mode='half_up');s=export(a);r=read_rows(s);self.assertEqual(len(r),163);self.assertTrue(all(x['observed_value']==x['full_value'] for x in r if x['kind']=='metric'))
 def test_raw_and_refusal(self):
  raw='=literal,"é"\r\n😀';a=dict(categories=[dict(id='A',count=raw)],places=2,mode='half_even');s=export(a);self.assertEqual(read_rows(s)[-1]['raw'],raw)
  for x in (s.replace(',field,',',kind,',1),s+'\r\n',s.replace('null','NaN',1)):
   with self.assertRaises(ValueError):read_rows(x)
  with self.assertRaises(ValueError):export(dict(categories=[dict(id='A',count='x'*4096)],places=2,mode='half_even'))
if __name__=='__main__':unittest.main()
