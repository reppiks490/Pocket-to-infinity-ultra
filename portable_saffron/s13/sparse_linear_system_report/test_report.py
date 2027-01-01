import unittest,json,re
from pathlib import Path
from system_report import render
class Test(unittest.TestCase):
 def test_sparse(self):
  s=render(json.loads(Path('example.json').read_text()));self.assertEqual(s.count('data-cell='),9);self.assertIn('unknown_incomplete',s);self.assertEqual(s.count('data-state="absent"'),1);self.assertEqual(s.count('data-state="zero"'),3);self.assertIn('No inferred zero',s)
 def test_contradiction(self):
  s=render(json.loads(Path('contradiction.json').read_text()));self.assertEqual(s.count('data-cell='),6);self.assertIn('inconsistent',s);self.assertIn('Contradiction witness',s);self.assertIn('0 = 1',s)
 def test_invalid(self):
  d=dict(columns=2,equations=[dict(coefficients={'0':False,'1':''},rhs=None)]);s=render(d);self.assertIn('data-state="invalid"',s);self.assertIn('data-state="blank"',s);self.assertIn('data-state="null"',s);self.assertIn('No complete equations',s)
  with self.assertRaises(ValueError):render(dict(columns=0,equations=[]))
if __name__=='__main__':unittest.main()
