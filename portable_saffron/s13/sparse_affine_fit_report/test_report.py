import unittest,json,re
from pathlib import Path
from fit_report import render
class Test(unittest.TestCase):
 def test_sparse(self):
  s=render(json.loads(Path('example.json').read_text()));self.assertEqual(re.findall(r'data-observation="([^"]+)"',s),['0','1','3']);self.assertEqual(s.count('data-fit-line='),1);self.assertIn('Outside fit range',s);self.assertIn('No imputation',s)
 def test_offset(self):
  s=render(json.loads(Path('complete.json').read_text()));self.assertEqual(s.count('data-observation='),4);self.assertEqual(s.count('data-fit-line='),1);self.assertIn('1000000000000000001',s)
 def test_unavailable(self):
  d=dict(rows=[dict(role='fit',x='0',y='1'),dict(role='fit',x='0',y='2')],tolerance='0');s=render(d);self.assertNotIn('data-fit-line=',s);self.assertIn('constant complete fit x',s)
  with self.assertRaises(ValueError):render(dict(rows=[{}],tolerance='0'))
if __name__=='__main__':unittest.main()
