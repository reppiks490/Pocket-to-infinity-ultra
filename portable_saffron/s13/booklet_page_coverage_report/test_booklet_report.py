import unittest,hashlib
from html.parser import HTMLParser
from render_booklet_coverage import render
from booklet_coverage import cover
def rec(p,t):return {"page":p,"text":t,"sha256":None if t is None else hashlib.sha256(t.encode()).hexdigest()}
class Parse(HTMLParser):
    def __init__(self):super().__init__();self.tables={};self.table=None;self.row=None;self.cell=None
    def handle_starttag(self,t,a):
        if t in ("script","iframe","object","embed","form"):raise AssertionError("active content")
        if t=="table":self.table=dict(a)["id"];self.tables[self.table]=[]
        if t=="tr" and self.table:self.row=[]
        if t=="td" and self.row is not None:self.cell=""
    def handle_data(self,d):
        if self.cell is not None:self.cell+=d
    def handle_endtag(self,t):
        if t=="td" and self.cell is not None:self.row.append(self.cell);self.cell=None
        if t=="tr" and self.row is not None:
            if self.row:self.tables[self.table].append(self.row)
            self.row=None
        if t=="table":self.table=None
class ReportTest(unittest.TestCase):
    def check(self,a):
        r=cover(a);h=render(a);p=Parse();p.feed(h);self.assertEqual(h,render(a))
        label={"not_supplied":"Not supplied","reported_null":"Reported null","empty":"Empty text","whitespace":"Whitespace only","text":"Text supplied","padding":"Padded blank"}
        def vals(x,keys):return [label[x[k]] if k=="state" else "—" if x[k] is None else str(x[k]) for k in keys]
        self.assertEqual(p.tables["pages"],[vals(x,("page","state","source_sha256","codepoints","utf8_bytes")) for x in r["pages"]])
        self.assertEqual(p.tables["slots"],[vals(x,("sheet","position","page","state","source_sha256","codepoints","utf8_bytes")) for x in r["slots"]])
        return h
    def test_sample(self):
        a={"title":"<script> café 🐸","pages":5,"records":[rec(1,None),rec(2,""),rec(3," "),rec(5,"🐸")]}
        h=self.check(a);self.assertIn("&lt;script&gt;",h);self.assertIn("Padded blank",h);self.assertIn("4/5",h);self.assertIn("3/5",h)
    def test_max_empty(self):
        self.check({"title":"Max","pages":256,"records":[rec(i,"x") for i in range(1,257)]})
        self.check({"title":"Empty","pages":1,"records":[]})
    def test_refuse(self):
        with self.assertRaises(ValueError):render({"title":"None","pages":0,"records":[]})
        with self.assertRaises(ValueError):render({"title":"Bad","pages":1,"records":[rec(2,"x")]})
if __name__=="__main__":unittest.main()
