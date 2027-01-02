import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from bundle_report import render
class P(HTMLParser):
 def __init__(self):super().__init__();self.tags=[]
 def handle_starttag(self,t,a):self.tags.append(t)
class Tests(unittest.TestCase):
 def test_receipt(self):
    a=render(json.loads(Path('example.json').read_text()));p=P();p.feed(a);self.assertEqual(p.tags.count('table'),3);self.assertEqual(p.tags.count('caption'),3);self.assertEqual(p.tags.count('tr'),8);self.assertNotIn('script',p.tags);self.assertIn('1367',a);self.assertIn('1718',a)
 def test_invalid(self):
    d=json.loads(Path('example.json').read_text());d['cases']['complete']['parts'][0]=90
    with self.assertRaises(ValueError):render(d)
    d=json.loads(Path('example.json').read_text());d['cases']['sparse']['units'][0]=250001
    with self.assertRaises(ValueError):render(d)
if __name__=='__main__':unittest.main()
