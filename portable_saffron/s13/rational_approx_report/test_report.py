import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from rational_report import render
class Reader(HTMLParser):
 def __init__(self):super().__init__();self.tags=[];self.attrs=[];self.text=[]
 def handle_starttag(self,t,a):self.tags.append(t);self.attrs.append(dict(a))
 def handle_data(self,d):self.text.append(d)
class Test(unittest.TestCase):
 def test_sample(self):
  s=render(json.loads(Path("example.json").read_text())); r=Reader();r.feed(s)
  self.assertEqual(r.tags.count("tr"),7);self.assertNotIn("script",r.tags)
  self.assertIn("Nearest error = nearest − exact",s);self.assertIn("infeasible",s)
 def test_max(self):
  a={"items":[{"id":str(i),"value":"-1/4097"} for i in range(64)],"max_denominator":4096,"tolerance":"0"}
  s=render(a);r=Reader();r.feed(s);self.assertEqual(r.tags.count("tr"),65);self.assertIn("1/16781312",s)
 def test_escaped(self):
  a={"items":[{"id":"a","value":"<b>💡&</b>"},{"id":"b"}],"max_denominator":7,"tolerance":"0"}
  s=render(a);r=Reader();r.feed(s);self.assertNotIn("b",r.tags);self.assertIn("&lt;b&gt;",s);self.assertIn("absent",s)
  a["items"][0]["value"]="a"*4095
  with self.assertRaises(ValueError):render(a)
if __name__=="__main__":unittest.main()
