import unittest,json,re
from pathlib import Path
from path_report import render
class Test(unittest.TestCase):
 def test_partial(self):
  s=render(json.loads(Path('example.json').read_text()));self.assertEqual(re.findall(r'data-segment="([^"]+)"',s),['0:1','3:4']);self.assertIn('Incomplete or invalid path',s);self.assertEqual(s.count('data-vertex='),4);self.assertNotIn('<polygon',s);self.assertIn('Known segment length',s)
 def test_complete(self):
  s=render(json.loads(Path('complete.json').read_text()));self.assertEqual(re.findall(r'data-segment="([^"]+)"',s),['0:1','1:2']);self.assertIn('Complete path',s);self.assertEqual(s.count('data-vertex='),3);self.assertNotIn('2:0',s)
 def test_invalid(self):
  d=dict(points=[dict(x='0',y='0'),dict(x='0',y='0')],closed=False,digits=8);s=render(d);self.assertNotIn('data-segment=',s);self.assertIn('invalid_zero_edge',s)
  with self.assertRaises(ValueError):render(dict(points=[{}],closed=False,digits=8))
if __name__=='__main__':unittest.main()
