import unittest,json
from pathlib import Path
from revision_report import render
class Tests(unittest.TestCase):
 def test_complete(self):
    s=render(json.loads(Path('complete-example.json').read_text()))
    self.assertIn('Added 1; removed 1; modified 1; unchanged 1',s);self.assertIn('\\u00e9',s);self.assertIn('e\\u0301',s);self.assertIn('<code>""</code>',s);self.assertNotIn('<script',s)
 def test_sparse(self):
    s=render(json.loads(Path('sparse-example.json').read_text()));self.assertIn('3 comparable / 6',s);self.assertIn('Complete comparison: unavailable',s);self.assertIn('Unavailable / not applicable',s)
if __name__=='__main__':unittest.main()
