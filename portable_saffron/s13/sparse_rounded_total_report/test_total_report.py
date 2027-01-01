import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from total_report import render
def lbl(x):return dict(display=x,places=0,mode='half_even')
def obj(ids,rs,t='0'):return dict(declared_ids=ids,records=[dict(id=i,value=v) for i,v in rs],total=lbl(t))
class Parse(HTMLParser):
 def __init__(self):super().__init__();self.tags=[];self.data=[]
 def handle_starttag(self,tag,attrs):self.tags.append(tag)
 def handle_data(self,data):self.data.append(data)
class Tests(unittest.TestCase):
 def test_sample(self):
  s=render(json.loads(Path(__file__).with_name('example.json').read_text()));p=Parse();p.feed(s)
  self.assertEqual(p.tags.count('h1'),1);self.assertEqual(p.tags.count('tr'),7)
  self.assertIn('Unknown: at least one declared label is unavailable',p.data)
  self.assertIn('(1/5, 2/5)',p.data)
  self.assertTrue('meta name="viewport"' in s and 'tabindex="0"' in s)
 def test_complete(self):
  self.assertIn('Compatible: at least one possible total exists',render(obj(['a'],[('a',lbl('0'))])))
  self.assertIn('Incompatible: no possible total intersection',render(obj(['a'],[('a',lbl('0'))],'10')))
 def test_literal_and_maximum(self):
  ids=[str(i) for i in range(64)]
  s=render(obj(ids,[('0','<b> & β')]+[(i,lbl('0')) for i in ids[1:]]));p=Parse();p.feed(s)
  self.assertNotIn('b',p.tags);self.assertNotIn('script',p.tags);self.assertEqual(p.tags.count('tr'),65)
  self.assertIn('&lt;b&gt; &amp;',s)
if __name__=='__main__':unittest.main()
