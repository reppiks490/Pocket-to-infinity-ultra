import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from bernstein_report import render
class Parser(HTMLParser):
 def __init__(self):super().__init__();self.captions=[];self.in_caption=False;self.cells=0;self.tags=[]
 def handle_starttag(self,tag,attrs):
  self.tags.append(tag)
  if tag=='caption':self.in_caption=True
  if tag=='td':self.cells+=1
 def handle_endtag(self,tag):
  if tag=='caption':self.in_caption=False
 def handle_data(self,v):
  if self.in_caption:self.captions.append(v)
class Test(unittest.TestCase):
 def check(self,d):
  a=render(d);self.assertEqual(a,render(d));p=Parser();p.feed(a);self.assertEqual(p.captions,['Summary and coefficient states','Supplied coefficients','Bernstein basis and midpoint halves','Exact bounds and outward decimal display','Query evidence']);self.assertNotIn('script',p.tags);self.assertNotIn('iframe',p.tags);return a,p
 def test_sample(self):
  a,p=self.check(json.loads(Path('example.json').read_text()));self.assertIn('Unavailable',a);self.assertEqual(p.cells,159)
 def test_max(self):
  a,p=self.check(dict(coefficients=[{'value':'1/999999999999'}]*13,degree=12,queries=[f'{i}/63' for i in range(64)],places=40));self.assertEqual(p.cells,677);self.assertNotIn('Unavailable</td>',a)
 def test_literals_and_refusal(self):
  a,p=self.check(dict(coefficients=[{'value':'<script> & é😀'}],degree=0,queries=['0'],places=2));self.assertIn('&lt;script&gt; &amp; é😀',a)
  with self.assertRaises(ValueError):render({})
if __name__=='__main__':unittest.main()
