import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from count_report import render
def lbl(x):return dict(display=x,places=0,mode='half_even')
def obj(ids,rs,n=100):return dict(denominator=n,declared_ids=ids,records=[dict(id=i,value=v) for i,v in rs])
class Parse(HTMLParser):
 def __init__(self):super().__init__();self.tags=[];self.data=[]
 def handle_starttag(self,tag,attrs):self.tags.append(tag)
 def handle_data(self,data):self.data.append(data)
class Tests(unittest.TestCase):
 def test_sample(self):
  s=render(json.loads(Path('example.json').read_text()));p=Parse();p.feed(s)
  self.assertEqual(p.tags.count('h1'),1);self.assertEqual(p.tags.count('tr'),7)
  self.assertIn('Unknown: at least one declared label is unavailable',p.data)
  self.assertIn('335–345',p.data);self.assertIn('335–350',s)
  self.assertIn('tabindex="0"',s)
 def test_complete(self):
  self.assertIn('Compatible abstract partition',render(obj(['a','b'],[('a',lbl('50')),('b',lbl('50'))])))
  s=render(obj(['a','b'],[('a',lbl('50')),('b',lbl('50'))],3))
  self.assertIn('Incompatible abstract partition',s);self.assertIn('Impossible label',s)
 def test_literal_and_maximum(self):
  ids=[str(i) for i in range(64)]
  s=render(obj(ids,[('0','<b> & β')]+[(i,lbl('2')) for i in ids[1:]],64));p=Parse();p.feed(s)
  self.assertNotIn('b',p.tags);self.assertNotIn('script',p.tags);self.assertEqual(p.tags.count('tr'),65);self.assertIn('&lt;b&gt; &amp;',s)
if __name__=='__main__':unittest.main()
