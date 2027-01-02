import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from reconcile_report import render
class P(HTMLParser):
 def __init__(self):super().__init__();self.tags=[]
 def handle_starttag(self,t,a):self.tags.append(t)
class Tests(unittest.TestCase):
 def test_delta(self):
    a=render(json.loads(Path('delta-example.json').read_text()));p=P();p.feed(a)
    self.assertIn('Canonical match: No',a);self.assertIn('Known receipt net difference: 0',a);self.assertIn('<td>-1</td>',a);self.assertNotIn('script',p.tags);self.assertEqual(p.tags.count('tr'),3)
 def test_sparse(self):
    a=render(json.loads(Path('sparse-example.json').read_text()));self.assertIn('absent',a);self.assertIn('Unavailable',a);self.assertIn('mismatch',a);self.assertIn('Covered reported rows: 1',a)
if __name__=='__main__':unittest.main()
