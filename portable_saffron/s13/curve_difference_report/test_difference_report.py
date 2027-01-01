import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from difference_report import report
def obj(a,b):return dict(left=a,right=b,places=2,mode="half_even")
class Tags(HTMLParser):
    def __init__(self,s):super().__init__();self.tags=[];self.feed(s)
    def handle_starttag(self,t,a):self.tags.append(t)
class Report(unittest.TestCase):
    def test_sample(self):
        d=json.loads(Path("example.json").read_text());s=report(d);self.assertEqual(s,report(d));self.assertIn('<dt>Full signed area</dt><dd class="unavailable">Unavailable</dd>',s);self.assertIn('<td>3</td><td>4</td><td>3</td><td>4</td><td>7/2</td><td>7/2</td>',s);self.assertEqual(Tags(s).tags.count("tr"),14);self.assertNotIn("script",Tags(s).tags)
    def test_max(self):
        s=report(obj([{"x":str(2*i),"y":"1"} for i in range(32)],[{"x":str(2*i+1),"y":"0"} for i in range(32)]));self.assertEqual(Tags(s).tags.count("tr"),127);self.assertIn('<dt>Full signed area</dt><dd class="known">61</dd>',s)
    def test_literal_and_refuse(self):
        a=[{"x":"0","y":"<b>&"},{"x":"1","y":"0"}];s=report(obj(a,[{"x":"0","y":"0"},{"x":"1","y":"0"}]));self.assertIn("&lt;b&gt;&amp;",s);self.assertNotIn("b",Tags(s).tags)
        with self.assertRaises(ValueError):report(obj(a[:1],a))
if __name__=="__main__":unittest.main()
