from html.parser import HTMLParser
import json,unittest
from pathlib import Path
from render_material import render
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
        self.assertEqual(p.tables["items"][1],["i0","kg","Planned","5","kg","json:\"0\"","17","1/10"])
        self.assertEqual(p.tables["items"][8],["i7","m","Absent stock","5","","Absent","",""])
        self.assertEqual(len(p.tables["items"]),9);self.assertFalse({"script","iframe","form"}&set(p.tags))
        self.assertIn("1/4",render(a));self.assertIn("Incomplete plan",render(a))
    def test_max_and_escape(self):
        a={"batches":2,"items":[{"id":f"i{i:03}","unit":"kg","per_batch":"0.1","pack_size":"0.03"} for i in range(500)],"stock":[{"id":f"i{i:03}","unit":"kg","available":"<example>雪"} for i in range(500)]}
        p=parse(a);self.assertEqual(len(p.tables["items"]),501);self.assertIn('json:"<example>\\u96ea"',p.tables["items"][1]);self.assertNotIn("example",p.tags)
        a["items"].reverse();a["stock"].reverse();self.assertEqual(render(a),render({"batches":2,"items":list(reversed(a["items"])),"stock":list(reversed(a["stock"]))}))
    def test_refusals(self):
        for a in ({},{"batches":True,"items":[],"stock":[]}):
            with self.assertRaises(ValueError):render(a)
if __name__=="__main__":unittest.main()
