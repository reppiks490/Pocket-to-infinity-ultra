import hashlib,unittest
from booklet_coverage import cover
def rec(p,t):return {"page":p,"text":t,"sha256":None if t is None else hashlib.sha256(t.encode()).hexdigest()}
class TestCoverage(unittest.TestCase):
    def test_mixed(self):
        a={"title":"Sample","pages":5,"records":[rec(5,"🐸"),rec(3," "),rec(1,None),rec(2,"")]}
        r=cover(a)
        self.assertEqual([(x["page"],x["state"]) for x in r["pages"]],[(1,"reported_null"),(2,"empty"),(3,"whitespace"),(4,"not_supplied"),(5,"text")])
        self.assertEqual([(x["sheet"],x["position"],x["page"],x["state"]) for x in r["slots"]],[(1,"front_left",None,"padding"),(1,"front_right",1,"reported_null"),(1,"back_left",2,"empty"),(1,"back_right",None,"padding"),(2,"front_left",None,"padding"),(2,"front_right",3,"whitespace"),(2,"back_left",4,"not_supplied"),(2,"back_right",5,"text")])
        self.assertEqual(r["summary"],{"original_pages":5,"supplied_records":4,"not_supplied":1,"reported_null":1,"empty":1,"whitespace":1,"text":1,"padding":3,"non_null_fraction":"3/5","supplied_fraction":"4/5"})
        self.assertEqual(r["pages"][-1]["utf8_bytes"],4);self.assertEqual(r["pages"][-1]["codepoints"],1)
        self.assertEqual(cover({**a,"records":a["records"][::-1]}),r)
    def test_max_and_empty(self):
        a={"title":"Max","pages":256,"records":[rec(i,"x") for i in range(1,257)]};r=cover(a)
        self.assertEqual(len(r["slots"]),256);self.assertEqual(len(r["plan"]["sheets"]),64);self.assertEqual(r["summary"]["supplied_fraction"],"1")
        self.assertEqual(sorted(x["page"] for x in r["slots"]),list(range(1,257)))
        e=cover({"title":"Blank","pages":1,"records":[]});self.assertEqual(e["summary"]["not_supplied"],1);self.assertEqual(e["summary"]["padding"],3)
    def test_refuse(self):
        a={"title":"Bad","pages":2,"records":[]}
        for records in ([rec(1,"a"),rec(1,"b")],[rec(3,"a")],[{"page":1,"text":"a","sha256":"0"*64}],[{"page":1,"text":None,"sha256":"0"*64}]):
            with self.assertRaises(ValueError):cover({**a,"records":records})
if __name__=="__main__":unittest.main()
