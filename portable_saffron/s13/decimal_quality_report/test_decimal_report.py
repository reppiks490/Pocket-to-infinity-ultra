import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from decimal_report import render
class Count(HTMLParser):
 def __init__(self):super().__init__();self.tags=[]
 def handle_starttag(self,tag,attrs):self.tags.append((tag,dict(attrs)))
class Test(unittest.TestCase):
 def test_sample(self):
  d=json.loads(Path('example.json').read_text());h=render(d);p=Count();p.feed(h)
  self.assertEqual(sum(t=='table' for t,_ in p.tags),5);self.assertEqual(sum(t=='caption' for t,_ in p.tags),5);self.assertIn('0.00',h);self.assertIn('-1/300',h);self.assertIn('Unavailable',h)
  self.assertTrue(all(a.get('scope')=='col' for t,a in p.tags if t=='th'));self.assertFalse(any(t in ('script','iframe','form','link') for t,_ in p.tags))
 def test_escape(self):
  h=render({'positions':[{'value':'<img src=x> & 😀'}],'places':2,'mode':'half_even'})
  self.assertIn('&lt;img src=x&gt; &amp;',h);self.assertNotIn('<img ',h)
 def test_max(self):
  h=render({'positions':[{'value':'1/549755813888'}]*128,'places':40,'mode':'half_up'})
  self.assertEqual(h.count('0.0000000000018189894035458564758300781250'),128)
  with self.assertRaises(ValueError):render({'positions':[],'places':2,'mode':'half_even'})
