import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from tolerance_report import render
class Count(HTMLParser):
 def __init__(self):super().__init__();self.tags=[]
 def handle_starttag(self,tag,attrs):self.tags.append((tag,dict(attrs)))
class Test(unittest.TestCase):
 def test_sample(self):
  h=render(json.loads(Path('example.json').read_text()));p=Count();p.feed(h)
  self.assertEqual(sum(t=='table' for t,_ in p.tags),5);self.assertEqual(sum(t=='caption' for t,_ in p.tags),5)
  self.assertIn('apparent_false_pass',h);self.assertIn('apparent_false_fail',h);self.assertIn('Unavailable',h);self.assertIn('Authoritative exact comparison',h)
  self.assertTrue(all(a.get('scope')=='col' for t,a in p.tags if t=='th'));self.assertFalse(any(t in ('script','iframe','form','link') for t,_ in p.tags))
 def test_escape(self):
  h=render({'pairs':[{'reference':'<img src=x> & 😀'}],'absolute':'0','relative':'0','places':2,'mode':'half_even'})
  self.assertIn('&lt;img src=x&gt; &amp;',h);self.assertNotIn('<img ',h)
 def test_max(self):
  h=render({'pairs':[{'reference':'1/3','candidate':'1/3'}]*128,'absolute':'0','relative':'0','places':40,'mode':'half_up'})
  self.assertEqual(h.count('0.'+'3'*40),256)
  with self.assertRaises(ValueError):render({'pairs':[],'absolute':'0','relative':'0','places':2,'mode':'half_even'})
