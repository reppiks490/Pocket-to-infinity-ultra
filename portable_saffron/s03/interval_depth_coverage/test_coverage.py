import unittest
from depth_coverage import coverage
def row(i,s,e,d,u="mm"):
    return {"id":i,"series":"Synthetic","start":s,"end":e,"unit":u,"depth":d}
def req(rows,end=12):
    return {"start_second":0,"end_second":end,"series":"Synthetic","intervals":rows}
class CoverageTest(unittest.TestCase):
    def test_mixed(self):
        a=req([row("C",7,10,"0.125","in"),row("A",1,3,"0"),row("B",3,5,None)])
        r=coverage(a)
        self.assertEqual([(v["start"],v["end"],v["status"],v["interval_id"]) for v in r["segments"]],[(0,1,"unsampled_gap",None),(1,3,"observed_zero","A"),(3,5,"reported_null","B"),(5,7,"unsampled_gap",None),(7,10,"observed_positive","C"),(10,12,"unsampled_gap",None)])
        self.assertEqual(r["seconds"],{"unsampled_gap":5,"observed_zero":2,"reported_null":2,"observed_positive":3})
        self.assertEqual(r["coverage"],{"observed":"5/12","reported_null":"1/6","unsampled_gap":"5/12"})
        self.assertEqual(r["ledger"]["known_depth_mm"],"127/40")
        self.assertEqual(coverage(req(list(reversed(a["intervals"]))))["segments"],r["segments"])
    def test_empty_and_zero(self):
        r=coverage(req([]))
        self.assertEqual(r["segments"],[{"start":0,"end":12,"status":"unsampled_gap","interval_id":None}])
        self.assertIsNone(r["ledger"]["known_depth_mm"])
        z=coverage(req([row("A",0,12,"0")]))
        self.assertEqual(z["coverage"]["observed"],"1")
        self.assertEqual(z["ledger"]["known_depth_mm"],"0")
    def test_max_and_refusal(self):
        r=coverage(req([row("I"+str(i),2*i+1,2*i+2,None if i%2 else "0.000001") for i in range(1024)],2049))
        self.assertEqual(len(r["segments"]),2049)
        self.assertEqual(r["seconds"],{"unsampled_gap":1025,"observed_zero":0,"reported_null":512,"observed_positive":512})
        self.assertEqual(r["segments"][0]["status"],"unsampled_gap")
        self.assertEqual(r["segments"][-1]["end"],2049)
        self.assertEqual(sum(v["end"]-v["start"] for v in r["segments"]),2049)
        for a in (req([row("A",0,3,"0"),row("B",2,5,None)]),req([row("A",0,3,"-1")]),req([row("A",0,3,"0","cm")])):
            with self.assertRaises(ValueError):coverage(a)
if __name__=="__main__":unittest.main()
