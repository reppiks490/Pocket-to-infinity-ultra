import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from rebin_report import report
class Tags(HTMLParser):
    def __init__(self,s):super().__init__();self.tags=[];self.feed(s)
    def handle_starttag(self,t,a):self.tags.append(t)
def d(a,b,m):return dict(source_edges=a,target_edges=b,mass=m,places=2,mode="half_even")
class Report(unittest.TestCase):
    def test_sample(self):
        x=json.loads(Path("example.json").read_text());s=report(x);self.assertEqual(report(x),s);self.assertIn('<dt>Full total mass</dt><dd class="unavailable">Unavailable</dd>',s);self.assertIn("<td>Unbounded</td>",s);self.assertEqual(Tags(s).tags.count("tr"),15)
    def test_max(self):
        a=list(map(str,range(33)));s=report(d(a,a,[{"value":"1"}]*32));self.assertEqual(Tags(s).tags.count("tr"),99);self.assertNotIn("<td>Unbounded</td>",s)
    def test_literal(self):
        s=report(d(["0","1"],["0","1"],[{"value":"<b>&"}]));self.assertIn("&lt;b&gt;&amp;",s);self.assertNotIn("b",Tags(s).tags);self.assertNotIn("script",Tags(s).tags)
        with self.assertRaises(ValueError):report(d(["0","1"],["0","2"],[{}]))
if __name__=="__main__":unittest.main()
