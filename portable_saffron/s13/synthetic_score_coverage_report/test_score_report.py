from html.parser import HTMLParser
import json,unittest
from pathlib import Path
from render_score import render,range_svg
class Parser(HTMLParser):
    def __init__(self):super().__init__();self.table=None;self.row=None;self.cell=None;self.tables={};self.tags=[];self.heading=[]
    def handle_starttag(self,t,a):
        self.tags.append(t)
        if t=="table":self.table=dict(a)["id"];self.tables[self.table]=[]
        if t=="tr":self.row=[]
        if t in ("td","th"):self.cell=""
    def handle_data(self,t):
        if self.cell is not None:self.cell+=t
    def handle_endtag(self,t):
        if t in ("td","th"):self.row.append(self.cell);self.cell=None
        if t=="tr":self.tables[self.table].append(self.row);self.row=None
        if t=="table":self.table=None
def parse(a):
    p=Parser();p.feed(render(a));return p
class Tests(unittest.TestCase):
    def test_example(self):
        a=json.loads(Path("example.json").read_text());p=parse(a)
        self.assertEqual(p.tables["items"][1],["a","4","4","Observed","json:3","75","75.00","No"])
        self.assertEqual(p.tables["items"][2],["b","1","4","Observed","json:0","0","0.00","No"])
        self.assertEqual(len(p.tables["items"]),7);self.assertFalse({"script","iframe","form"}&set(p.tags))
        self.assertIn("5/12",render(a));self.assertIn("250/3",render(a));self.assertIn("Unresolved",render(a));self.assertIn('data-lower="275"',render(a));self.assertIn('data-upper="800"',render(a))
    def test_max_and_escape(self):
        a={"items":[{"id":f"i{i:03}","maximum":10,"weight":i+1} for i in range(500)],"observations":[{"id":f"i{i:03}","earned":"<example>雪"} for i in range(500)],"threshold_percent":"70","places":2,"mode":"half_even"}
        p=parse(a);self.assertEqual(len(p.tables["items"]),501);self.assertIn('json:"<example>\\u96ea"',p.tables["items"][1]);self.assertNotIn("example",p.tags)
        a["items"].reverse();a["observations"].reverse();self.assertEqual(render(a),render({"items":list(reversed(a["items"])),"observations":list(reversed(a["observations"])),"threshold_percent":"70","places":2,"mode":"half_even"}))
    def test_point_interval_marker(self):
        for percent,x in (("0","50"),("25","275"),("100","950"),("100/3","350")):
            h=range_svg({"lower_percent":percent,"upper_percent":percent},"25")
            self.assertIn('<circle cx="'+x+'" cy="32" r="5"',h)
        self.assertNotIn("<circle",range_svg({"lower_percent":"25","upper_percent":"50"},"25"))
    def test_threshold_outline(self):
        h=range_svg({"lower_percent":"25","upper_percent":"75"},"50")
        self.assertIn('stroke="#fff" stroke-width="7"',h)
        self.assertIn('stroke="#172b3c" stroke-width="3"',h)
    def test_refusals(self):
        for a in ({},{"items":[],"observations":[],"threshold_percent":"101","places":2,"mode":"half_even"}):
            with self.assertRaises(ValueError):render(a)
if __name__=="__main__":unittest.main()
