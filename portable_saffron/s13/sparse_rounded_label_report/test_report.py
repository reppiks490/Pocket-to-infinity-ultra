import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from label_report import render,esc
def r(i,d,p=0,m='half_even'):return {'id':i,'label':{'display':d,'places':p,'mode':m}}
class Scan(HTMLParser):
 def __init__(self):super().__init__();self.tags=[]
 def handle_starttag(self,t,a):self.tags.append(t)
class Tests(unittest.TestCase):
 def test_sample(self):
  s=render(json.loads(Path('example.json').read_text()));self.assertIn('observed compatible set does not establish complete compatibility',s);self.assertIn('<td>1/2</td>',s);self.assertIn('not proof of an actual original',s);p=Scan();p.feed(s);self.assertEqual(p.tags.count('tr'),24);self.assertEqual(p.tags.count('script'),0)
 def test_max_and_empty(self):
  s=render({'items':[r(str(i),'0.00',2) for i in range(64)]});p=Scan();p.feed(s);self.assertEqual(p.tags.count('tr'),82)
  e=render({'items':[r('a','0',0,'half_up'),r('b','1',0,'half_up')]});self.assertIn('not a valid interval',e)
 def test_escape_and_refusal(self):
  self.assertEqual(esc('<x>&"'),'&lt;x&gt;&amp;&quot;')
  with self.assertRaises(ValueError):render({'items':[{'id':str(i)} for i in range(65)]})
if __name__=='__main__':unittest.main()
