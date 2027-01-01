import json,unittest
from html.parser import HTMLParser
from pathlib import Path
from affine_report import render,esc
class Scan(HTMLParser):
 def __init__(self):super().__init__();self.tags=[]
 def handle_starttag(self,t,a):self.tags.append(t)
class Tests(unittest.TestCase):
 def test_sample(self):
  s=render(json.loads(Path('example.json').read_text()));self.assertIn('Distinct exact points share a rounded display',s);self.assertIn('Not available is not zero',s);self.assertIn('<td>1/3</td>',s);p=Scan();p.feed(s);self.assertEqual(p.tags.count('tr'),2+31+6);self.assertEqual(p.tags.count('script'),0)
 def test_max(self):
  o={'matrix':[['0','0','1'],['0','0','1']],'items':[{'id':str(i),'x':str(i),'y':'0'} for i in range(64)],'places':0,'mode':'half_even'}
  s=render(o);p=Scan();p.feed(s);self.assertEqual(p.tags.count('tr'),97);self.assertIn('<td>inverse_0_0</td><td>Not available</td>',s)
 def test_escape_and_bound(self):
  self.assertEqual(esc('<x>&"'),'&lt;x&gt;&amp;&quot;')
  with self.assertRaises(ValueError):render({'matrix':[['1','0','0'],['0','1','0']],'items':[{'id':'a'}]*65,'places':0,'mode':'half_even'})
if __name__=='__main__':unittest.main()
