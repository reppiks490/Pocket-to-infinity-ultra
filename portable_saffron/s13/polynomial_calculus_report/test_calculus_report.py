import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from calculus_report import report
class Tags(HTMLParser):
    def __init__(self,s):super().__init__();self.tags=[];self.feed(s)
    def handle_starttag(self,t,a):self.tags.append(t)
def d(c,a="0",b="1"):return dict(coefficients=c,bounds=[a,b],places=2,mode="half_even")
class Report(unittest.TestCase):
    def test_sample(self):
        x=json.loads(Path("example.json").read_text());s=report(x);self.assertEqual(report(x),s);self.assertIn('<dt>Full signed integral</dt><dd class="unavailable">Unavailable</dd>',s);self.assertIn("<td>signed_integral</td><td>14/3</td><td>Unavailable</td><td>[4]</td>",s);self.assertEqual(Tags(s).tags.count("tr"),33)
    def test_max(self):
        s=report(d([{"value":"1"}]*32));self.assertEqual(Tags(s).tags.count("tr"),137);self.assertIn("<td>derivative_at_end</td><td>496</td><td>496</td>",s)
    def test_literal(self):
        s=report(d([{"value":"<b>&"}]));self.assertIn("&lt;b&gt;&amp;",s);self.assertNotIn("b",Tags(s).tags);self.assertNotIn("script",Tags(s).tags)
        with self.assertRaises(ValueError):report(d([]))
if __name__=="__main__":unittest.main()
