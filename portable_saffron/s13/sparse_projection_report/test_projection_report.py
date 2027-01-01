import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from projection_report import render
class Parser(HTMLParser):
 def __init__(self):super().__init__();self.tags=[]
 def handle_starttag(self,t,a):self.tags.append(t)
class Test(unittest.TestCase):
 def test_example(self):
  h=render(json.loads(Path(__file__).with_name('example.json').read_text()));p=Parser();p.feed(h)
  self.assertEqual(p.tags.count('tr'),6);self.assertNotIn('script',p.tags)
  for s in ['1/5','-2/5','unknown','Not available','Observed paired subspace only']:self.assertIn(s,h)
 def test_max(self):
  h=render(dict(items=[dict(id=str(i),vector=str(i),axis=str(i)) for i in range(32)],places=32,mode='half_even'));p=Parser();p.feed(h);self.assertEqual(p.tags.count('tr'),33)
 def test_missing_and_refusal(self):
  h=render(dict(items=[dict(id='x',vector='0')],places=0,mode='half_even'));self.assertIn('unknown_no_pairs',h)
  with self.assertRaises(ValueError):render({})
if __name__=='__main__':unittest.main()
