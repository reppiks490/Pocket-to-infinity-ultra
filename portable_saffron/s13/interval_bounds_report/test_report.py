import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from interval_report import render
class Reader(HTMLParser):
 def __init__(self):super().__init__();self.tags=[]
 def handle_starttag(self,t,a):self.tags.append(t)
class Test(unittest.TestCase):
 def test_sample(self):
  s=render(json.loads(Path("example.json").read_text()));r=Reader();r.feed(s)
  self.assertEqual(r.tags.count("tr"),6);self.assertNotIn("script",r.tags);self.assertIn("Independent set membership",s)
  self.assertIn("undefined_possible_zero",s);self.assertIn("incomplete",s)
 def test_max(self):
  a={"items":[{"id":str(i),"op":"add","left":["-1/3","2/3"],"right":["0","0"]} for i in range(64)],"places":32};s=render(a);r=Reader();r.feed(s);self.assertEqual(r.tags.count("tr"),65)
  self.assertIn("-0."+"3"*31+"4",s)
 def test_escape(self):
  a={"items":[{"id":"a","op":"add","left":"<b>&💡</b>"}],"places":0}
  s=render(a);r=Reader();r.feed(s);self.assertNotIn("b",r.tags);self.assertIn("&lt;b&gt;",s)
  a["items"][0]["left"]="a"*4095
  with self.assertRaises(ValueError):render(a)
if __name__=="__main__":unittest.main()
