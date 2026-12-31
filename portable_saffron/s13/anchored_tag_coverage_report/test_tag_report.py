import unittest,hashlib
from html.parser import HTMLParser
from render_tag_coverage import render
from tag_coverage import cover
def note(i,body,claims):
    return {"id":i,"text":body,"sha256":hashlib.sha256(body.encode()).hexdigest(),"tags":[{"tag":t,"start":s,"end":e,"quote":body[s:e]} for t,s,e in claims]}
class Parse(HTMLParser):
    def __init__(self):
        super().__init__();self.tables={};self.table=None;self.row=None;self.cell=None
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
        self.assertEqual(p.tables["notes"],[[str(n[k]) for k in ("note_id","body_state","source_sha256","codepoints","utf8_bytes","anchor_count","distinct_supplied_tags")] for n in r["rows"]])
        self.assertEqual(p.tables["tags"],[[str(t[k]) for k in ("tag","notes_with_anchor","notes_without_anchor","anchor_count","supplied_note_fraction")] for t in r["tag_summary"]])
        self.assertEqual(p.tables["anchors"],[[str(t["tag"]),str(x["note_id"]),str(x["start"]),str(x["end"]),str(x["source_sha256"])] for t in r["anchor_index"]["tags"] for x in t["anchors"]])
        return h
    def test_literal(self):
        a={"notes":[note("A","abcd",[("<script>",0,1),('cafe\u0301',1,2),('🐸',2,3)]),note("B"," ",[])]}
        h=self.check(a);self.assertIn("&lt;script&gt;",h);self.assertIn("not topic absence",h)
    def test_max_and_empty(self):
        self.check({"notes":[note("N"+str(i).zfill(2),"abcd",[(f"T{(i*4+j)%64:02}",j,j+1) for j in range(4)]) for i in range(64)]})
        self.check({"notes":[note("A","",[])]})
    def test_refusals(self):
        with self.assertRaises(ValueError):render({"notes":[]})
        bad=note("A","abc",[("tag",0,1)]);bad["tags"][0]["quote"]="b"
        with self.assertRaises(ValueError):render({"notes":[bad]})
if __name__=="__main__":unittest.main()
