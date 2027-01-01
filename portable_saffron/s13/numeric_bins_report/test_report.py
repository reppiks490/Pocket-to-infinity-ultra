import json,unittest
from html.parser import HTMLParser
from pathlib import Path
from bin_report import render,esc
class Scan(HTMLParser):
 def __init__(self):super().__init__();self.tags=[]
 def handle_starttag(self,t,a):self.tags.append(t)
class Tests(unittest.TestCase):
 def test_sample(self):
  s=render(json.loads(Path("example.json").read_text()))
  self.assertIn("In-range paired mass",s);self.assertIn("Not available is not zero",s);self.assertIn("<td>below</td>",s)
  p=Scan();p.feed(s);self.assertEqual(p.tags.count("tr"),2+4+7);self.assertEqual(p.tags.count("script"),0)
 def test_max(self):
  s=render({"grid":{"mode":"uniform","lower":"0","upper":"1","bins":64,"places":0},"items":[{"id":str(i),"value":str(i)+"/64","weight":"0"} for i in range(64)]})
  self.assertIn("Rounded endpoint labels collide",s);p=Scan();p.feed(s);self.assertEqual(p.tags.count("tr"),132)
 def test_escape_and_bound(self):
  self.assertEqual(esc('<x>&"'),"&lt;x&gt;&amp;&quot;")
  with self.assertRaises(ValueError):render({"grid":{"mode":"uniform","lower":"0","upper":"1","bins":65,"places":0},"items":[{"id":"x","value":"0","weight":"1"}]})
if __name__=="__main__":unittest.main()
