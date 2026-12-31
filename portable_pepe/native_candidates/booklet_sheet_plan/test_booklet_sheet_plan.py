import csv,io,hashlib,unittest
from html.parser import HTMLParser
from booklet_sheet_plan import plan
class Table(HTMLParser):
    def __init__(self):super().__init__();self.inside=False;self.cells=[];self.row=None;self.cell=None
    def handle_starttag(self,tag,attrs):
        assert tag not in {"script","iframe","img","link"}
        assert all(k not in {"src","href"} for k,v in attrs)
        if tag=="tbody":self.inside=True
        if self.inside and tag=="tr":self.row=[]
        if self.inside and tag=="td":self.cell=""
    def handle_data(self,v):
        if self.cell is not None:self.cell+=v
    def handle_endtag(self,tag):
        if self.inside and tag=="td":self.row.append(self.cell);self.cell=None
        if self.inside and tag=="tr":self.cells.append(self.row);self.row=None
        if tag=="tbody":self.inside=False
class Tests(unittest.TestCase):
    def test_all_counts(self):
        for n in range(1,257):
            r=plan({"title":"Original & <example> 🐸","pages":n})
            p=((n+3)//4)*4
            # Independent folding simulation: read outer right fronts and backs, then inner
            # left back/front in reverse sheet order.
            sequence=[x[k] for x in r["sheets"] for k in ("front_right","back_left")]+[x[k] for x in reversed(r["sheets"]) for k in ("back_right","front_left")]
            self.assertEqual(sequence,list(range(1,n+1))+[None]*(p-n))
            self.assertEqual(r["blank_pages"],p-n)
            fields=["sheet","front_left","front_right","back_left","back_right"]
            parser=Table();parser.feed(r["html"])
            self.assertEqual(parser.cells,[[str(x[f]) if x[f] is not None else "Blank" for f in fields] for x in r["sheets"]])
            self.assertEqual(list(csv.reader(io.StringIO(r["csv"])))[1:],[[str(x[f]) if x[f] is not None else "" for f in fields] for x in r["sheets"]])
            self.assertEqual(hashlib.sha256(r["html"].encode()).hexdigest(),r["html_sha256"])
        print("Independent folded page plans: 256")
    def test_known(self):
        r=plan({"title":"Eight pages","pages":8})
        self.assertEqual(r["sheets"],[{"sheet":1,"front_left":8,"front_right":1,"back_left":2,"back_right":7},{"sheet":2,"front_left":6,"front_right":3,"back_left":4,"back_right":5}])
    def test_refusals(self):
        bad=[None,{},{"title":"A","pages":True},{"title":"A","pages":0},{"title":"A","pages":257},{"title":"A","pages":1.0},{"title":"","pages":1},{"title":"\x00","pages":1},{"title":"\ud800","pages":1},{"title":"x"*121,"pages":1}]
        for a in bad:
            with self.assertRaises(ValueError):plan(a)
        print("Refusals:",len(bad))
if __name__=="__main__":unittest.main()
