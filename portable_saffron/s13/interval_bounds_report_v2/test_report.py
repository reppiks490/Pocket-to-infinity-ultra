import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from portable_report import render
class Reader(HTMLParser):
 def __init__(self):super().__init__();self.tags=[];self.data=[]
 def handle_starttag(self,t,a):self.tags.append(t)
 def handle_data(self,d):self.data.append(d)
class Test(unittest.TestCase):
 def test_sample(self):
  s=render(json.loads(Path("example.json").read_text()));r=Reader();r.feed(s)
  self.assertEqual(r.tags.count("tr"),6);self.assertNotIn("script",r.tags)
  self.assertIn("9007199254740993",r.data);self.assertIn("Too large for safe number",r.data);self.assertIn("undefined_possible_zero",r.data)
 def test_max(self):
  a={"items":[{"id":str(i),"op":"add","left":["0","1"],"right":["0","0"]} for i in range(64)],"places":32}
  s=render(a);r=Reader();r.feed(s);self.assertEqual(r.tags.count("tr"),65);self.assertIn(str(10**32+1),r.data)
 def test_zero_escape(self):
  a={"items":[{"id":"a","op":"add","left":["1/3","2/3"],"right":["0","0"]},{"id":"b","op":"add","left":"<b>&💡</b>"}],"places":0}
  s=render(a);r=Reader();r.feed(s);self.assertNotIn("b",r.tags);self.assertIn("&lt;b&gt;",s);self.assertIn("0",r.data)
  a["items"][1]["left"]="a"*4095
  with self.assertRaises(ValueError):render(a)
if __name__=="__main__":unittest.main()
