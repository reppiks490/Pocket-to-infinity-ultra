import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from contingency_report import render
class Count(HTMLParser):
 def __init__(self):super().__init__();self.tags=[]
 def handle_starttag(self,tag,attrs):self.tags.append((tag,dict(attrs)))
class Test(unittest.TestCase):
 def test_sample(self):
  h=render(json.loads(Path('example.json').read_text()));p=Count();p.feed(h)
  self.assertEqual(sum(t=='table' for t,_ in p.tags),5);self.assertEqual(sum(t=='caption' for t,_ in p.tags),5);self.assertIn('Unavailable',h);self.assertIn('Row and column margins',h);self.assertIn('Exact reference and residuals',h)
  self.assertTrue(all(a.get('scope')=='col' for t,a in p.tags if t=='th'));self.assertFalse(any(t in ('script','iframe','form','link') for t,_ in p.tags))
 def test_escape(self):
  h=render({'cells':[[{'value':'<img src=x> & 😀'},{}],[{},{}]],'places':2,'mode':'half_even'})
  self.assertIn('&lt;img src=x&gt; &amp;',h);self.assertNotIn('<img ',h)
 def test_max(self):
  h=render({'cells':[[{'value':999999999999}]*16]*16,'places':40,'mode':'half_up'})
  self.assertEqual(h.count('999999999999.'+'0'*40),256)
  with self.assertRaises(ValueError):render({'cells':[],'places':2,'mode':'half_even'})
