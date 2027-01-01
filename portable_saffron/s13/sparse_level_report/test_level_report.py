import json,unittest
from pathlib import Path
from html.parser import HTMLParser
from level_report import render
class Parser(HTMLParser):
 def __init__(self):super().__init__();self.tags=[]
 def handle_starttag(self,t,a):self.tags.append(t)
class Test(unittest.TestCase):
 def test_example(self):
  h=render(json.loads(Path(__file__).with_name('example.json').read_text()));p=Parser();p.feed(h)
  self.assertEqual(p.tags.count('tr'),10);self.assertNotIn('script',p.tags)
  for x in ['interval','2.00','3.00','unknown','Not available']:self.assertIn(x,h)
 def test_max(self):
  h=render(dict(items=[dict(id=str(i),x=str(i),y=str((-1)**i)) for i in range(64)],target='0',places=32,mode='half_even'));p=Parser();p.feed(h);self.assertEqual(p.tags.count('tr'),129)
 def test_missing(self):
  h=render(dict(items=[dict(id='x',x='0')],target='0',places=0,mode='half_even'));self.assertIn('unknown_no_observations',h)
  with self.assertRaises(ValueError):render({})
if __name__=='__main__':unittest.main()
