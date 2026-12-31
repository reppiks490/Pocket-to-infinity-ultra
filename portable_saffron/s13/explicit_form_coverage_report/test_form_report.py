from html.parser import HTMLParser
import json,unittest
from pathlib import Path
from render_form import render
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
        self.assertEqual(p.tables["fields"][1],["approved","boolean","2","1","1/2","1","1","2","0","0","0","2","1"])
        self.assertEqual(p.tables["forms"][1],["a","2","2","1"])
        self.assertEqual(p.tables["cells"][1],["a","approved","required","valid","json:false","No"])
        self.assertEqual(len(p.tables["cells"]),13);self.assertFalse({"script","iframe","form"}&set(p.tags))
        self.assertIn("2/5",render(a))
    def test_max_and_escape(self):
        fields={f"f{i:02}":"text" for i in range(32)}
        a={"fields":fields,"rows":[{"id":f"r{i:03}","roles":dict.fromkeys(fields,"required"),"values":{"f00":"<example>雪"}} for i in range(100)]}
        p=parse(a);self.assertEqual(len(p.tables["cells"]),3201);self.assertIn('json:"<example>\\u96ea"',p.tables["cells"][1])
        self.assertNotIn("example",p.tags);a["rows"].reverse();self.assertEqual(render(a),render({"fields":fields,"rows":list(reversed(a["rows"]))}))
    def test_refusals(self):
        for a in ({},{"fields":{"x":"integer"},"rows":[{"id":"a","roles":{},"values":{}}]}):
            with self.assertRaises(ValueError):render(a)
if __name__=="__main__":unittest.main()
