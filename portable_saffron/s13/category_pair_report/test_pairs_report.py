import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from pairs_report import render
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
  a=render(d);self.assertEqual(a,render(d));p=Parser();p.feed(a);self.assertEqual(p.captions,['Coverage and states','Exact pair metrics','Independent rounded percentages','Rounding drift in percentage points','Category evidence — observed subset contributions']);self.assertNotIn('script',p.tags);return a,p
 def test_sample(self):
  a,p=self.check(json.loads(Path('example.json').read_text()));self.assertIn('Unavailable',a);self.assertEqual(p.cells,138)
 def test_max(self):
  a,p=self.check(dict(categories=[dict(id=f'C{i}',count=999999999999) for i in range(128)],places=40,mode='half_even'));self.assertEqual(p.cells,985);self.assertNotIn('Unavailable</td>',a)
 def test_literals_refusal(self):
  a,p=self.check(dict(categories=[dict(id='A',count='<script> & é😀')],places=2,mode='half_even'));self.assertIn('&lt;script&gt; &amp; é😀',a)
  with self.assertRaises(ValueError):render({})
if __name__=='__main__':unittest.main()
