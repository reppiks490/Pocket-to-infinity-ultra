import unittest,csv,io,hashlib
from booklet_coverage_csv import export_csv,verify_csv
def rec(p,t):return {"page":p,"text":t,"sha256":None if t is None else hashlib.sha256(t.encode()).hexdigest()}
def grid(s):return list(csv.reader(io.StringIO(s,newline=""),strict=True))
class CsvTest(unittest.TestCase):
    def test_mixed(self):
        a={"title":'=title, "café" 🐸',"pages":5,"records":[rec(5,"🐸"),rec(3," "),rec(1,None),rec(2,"")]}
        s=export_csv(a);g=grid(s);p=[r for r in g[1:] if r[0]=="s:page"];q=[r for r in g[1:] if r[0]=="s:slot"]
        self.assertEqual([(r[3],r[6]) for r in p],[("i:1","s:reported_null"),("i:2","s:empty"),("i:3","s:whitespace"),("i:4","s:not_supplied"),("i:5","s:text")])
        self.assertEqual([(r[4],r[5],r[3],r[6]) for r in q],[("i:1","s:front_left","n:","s:padding"),("i:1","s:front_right","i:1","s:reported_null"),("i:1","s:back_left","i:2","s:empty"),("i:1","s:back_right","n:","s:padding"),("i:2","s:front_left","n:","s:padding"),("i:2","s:front_right","i:3","s:whitespace"),("i:2","s:back_left","i:4","s:not_supplied"),("i:2","s:back_right","i:5","s:text")])
        self.assertIn(["s:meta","s:title",'s:=title, "café" 🐸']+["n:"]*7,g)
        self.assertEqual(p[-1][-2:],["i:1","i:4"]);self.assertTrue(verify_csv(a,s))
        self.assertEqual(export_csv({**a,"records":a["records"][::-1]}),s)
        self.assertNotIn("\n",s.replace("\r\n",""))
    def test_max_empty(self):
        for a in ({"title":"Max","pages":256,"records":[rec(i,"x") for i in range(1,257)]},{"title":"Empty","pages":1,"records":[]}):
            s=export_csv(a);g=grid(s);self.assertEqual(len([r for r in g if r[0]=="s:page"]),a["pages"])
            self.assertEqual(len([r for r in g if r[0]=="s:slot"]),4*((a["pages"]+3)//4));self.assertTrue(verify_csv(a,s))
    def test_refuse(self):
        a={"title":"Test","pages":2,"records":[rec(1,"x")]};s=export_csv(a)
        for v in (s.replace("s:padding","s:not_supplied"),s.replace("\r\n","\n"),s+"\r\n"):
            with self.assertRaises(ValueError):verify_csv(a,v)
        with self.assertRaises(ValueError):export_csv({**a,"records":[rec(3,"x")]})
if __name__=="__main__":unittest.main()
