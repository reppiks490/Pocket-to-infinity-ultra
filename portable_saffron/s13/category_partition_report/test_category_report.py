import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from category_report import report
def d(a,b,lo="0",hi="7"):return dict(domain=[lo,hi],left=a,right=b,places=2,mode="half_even")
class Tags(HTMLParser):
    def __init__(self,s):super().__init__();self.tags=[];self.feed(s)
    def handle_starttag(self,t,a):self.tags.append(t)
class Report(unittest.TestCase):
    def test_sample(self):
        x=json.loads(Path("example.json").read_text());s=report(x);self.assertEqual(s,report(x));self.assertIn("<td>both_match</td><td>2</td><td>2.00</td>",s);self.assertEqual(Tags(s).tags.count("tr"),35);self.assertNotIn("script",Tags(s).tags)
    def test_max(self):
        x=d([dict(start=str(4*i+1),end=str(4*i+2),label="a") for i in range(32)],[dict(start=str(4*i+3),end=str(4*i+4),label="b") for i in range(32)],"0","129");s=report(x)
        self.assertEqual(Tags(s).tags.count("tr"),214);self.assertIn("<td>neither</td><td>65</td>",s)
    def test_refused_and_literal(self):
        x=d([dict(start="100000000000",end="100000000000.000000000001",label="a"),dict(start="100000000000.000000000001",end="100000000001",label="<b>&")],[],"100000000000","100000000001");s=report(x)
        self.assertIn("refused_exact_length_outside_display_input_bound",s);self.assertIn("&lt;b&gt;&amp;",s);self.assertNotIn("b",Tags(s).tags)
        with self.assertRaises(ValueError):report(d([],[],"0","0"))
if __name__=="__main__":unittest.main()
