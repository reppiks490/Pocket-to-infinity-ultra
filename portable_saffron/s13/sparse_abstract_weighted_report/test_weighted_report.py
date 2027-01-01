import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from weighted_report import render
def box(w='1'):return dict(value_low='0',value_high='1',weight_low=w,weight_high=w)
def obj(ids,rs):return dict(declared_ids=ids,records=[dict(id=i,value=v) for i,v in rs],places=2,mode='half_even')
class Parse(HTMLParser):
 def __init__(self):super().__init__();self.tags=[];self.data=[]
 def handle_starttag(self,t,a):self.tags.append(t)
 def handle_data(self,d):self.data.append(d)
class Tests(unittest.TestCase):
 def test_sample(self):
  s=render(json.loads(Path('example.json').read_text()));p=Parse();p.feed(s)
  self.assertEqual(p.tags.count('h1'),1);self.assertEqual(p.tags.count('tr'),7)
  self.assertIn('Complete range unknown: missing labels',p.data);self.assertIn('[1, 4]',p.data);self.assertIn('[2, 6]',p.data)
 def test_complete(self):
  self.assertIn('Complete mean undefined: all weights zero',render(obj(['a'],[('a',box('0'))])))
  self.assertIn('Complete conditional range defined',render(obj(['a'],[('a',box())])))
 def test_literal_max(self):
  ids=[str(i) for i in range(64)];s=render(obj(ids,[('0','<b> & β')]+[(i,box()) for i in ids[1:]]));p=Parse();p.feed(s)
  self.assertNotIn('b',p.tags);self.assertNotIn('script',p.tags);self.assertEqual(p.tags.count('tr'),65);self.assertIn('&lt;b&gt; &amp;',s)
if __name__=='__main__':unittest.main()
