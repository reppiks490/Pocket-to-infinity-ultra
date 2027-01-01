import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from diff_report import render,esc
class Scan(HTMLParser):
 def __init__(self):super().__init__();self.tags=[]
 def handle_starttag(self,t,a):self.tags.append(t)
class Tests(unittest.TestCase):
 def test_sample(self):
  s=render(json.loads(Path('example.json').read_text()));self.assertIn('Rounding source values first changes',s);self.assertIn('<td>-49/25</td>',s);self.assertIn('Not available is not zero',s);p=Scan();p.feed(s);self.assertEqual(p.tags.count('tr'),6+5+4+30);self.assertEqual(p.tags.count('script'),0)
 def test_max(self):
  s=render({'items':[{'id':str(i),**({'value':str(i)} if i%8 else {})} for i in range(64)],'order':8,'places':0,'mode':'half_even'});p=Scan();p.feed(s);self.assertEqual(p.tags.count('tr'),11+5+9+540);self.assertIn('Order 8 windows',s)
 def test_escape_and_refusal(self):
  self.assertEqual(esc('<x>&"'),'&lt;x&gt;&amp;&quot;')
  with self.assertRaises(ValueError):render({'items':[{'id':str(i)} for i in range(65)],'order':1,'places':0,'mode':'half_even'})
if __name__=='__main__':unittest.main()
