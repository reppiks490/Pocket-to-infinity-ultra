import unittest,json,hashlib
from pathlib import Path
from dispersion_csv import export,read_rows
class Test(unittest.TestCase):
 def test_sample(self):
  a=json.loads(Path('example.json').read_text());s=export(a);self.assertEqual(s,export(a));r=read_rows(s);self.assertEqual(len(r),25);self.assertEqual([x['state'] for x in r if x['kind']=='record'],['observed','observed','absent','null','blank','invalid','observed']);self.assertTrue(all(x['full_exact'] is None for x in r if x['kind']=='metric'))
 def test_max_reference(self):
  from grid import fixtures,reference
  hashes=['3dfbcd4a2a1da3ce206e54c43f66382e87e7314a8c12409b96a7f2cbdb0a12d1','38d3493a13094699e9f71981b2bf90e21d4dddd39e317d3e43a293244163b545']
  for a,h in zip(fixtures().values(),hashes):
   s=export(a);self.assertEqual(s,reference(a));self.assertEqual(hashlib.sha256(s.encode()).hexdigest(),h);self.assertEqual(len(read_rows(s)),146)
 def test_refusals_and_raw(self):
  v='=literal,"é"\r\n😀';a=dict(values=[dict(value=v)],places=2,mode='half_even');s=export(a);self.assertEqual(read_rows(s)[-1]['raw'],v)
  for bad in (s.replace(',field,',',kind,',1),s+'\r\n',s.replace('null','NaN',1)):
   with self.assertRaises(ValueError):read_rows(bad)
  with self.assertRaises(ValueError):export(dict(values=[dict(value='x'*4096)],places=2,mode='half_even'))
if __name__=='__main__':unittest.main()
