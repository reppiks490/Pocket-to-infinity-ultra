import unittest,json
from pathlib import Path
from polygon_report import render
class Test(unittest.TestCase):
 def test_valid(self):
  a=json.loads(Path('valid.json').read_text());h=render(a);self.assertIn('data-valid-ring="true"',h);self.assertIn('data-centroid="true"',h);self.assertIn('11/10',h);self.assertNotIn('<script',h);self.assertEqual(h,render(a))
 def test_missing(self):
  a=json.loads(Path('example.json').read_text());h=render(a);self.assertNotIn('data-valid-ring',h);self.assertNotIn('data-centroid',h);self.assertIn('No polygon inferred',h)
 def test_invalid(self):
  a=dict(points=[dict(x='0',y='0'),dict(x='1',y='1'),dict(x='0',y='1'),dict(x='1',y='0')]);h=render(a);self.assertNotIn('data-valid-ring',h);self.assertIn('invalid_geometry',h)
  with self.assertRaises(ValueError):render(dict(points=[]))
if __name__=='__main__':unittest.main()
