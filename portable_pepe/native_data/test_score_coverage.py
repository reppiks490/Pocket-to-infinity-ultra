import unittest,math
from score_coverage import audit
def sample():
    items=[{"id":k,"maximum":4,"weight":w} for k,w in zip("abcdef",(4,1,3,2,1,1))]
    observed=[{"id":"a","earned":3},{"id":"b","earned":0},{"id":"c","earned":None},{"id":"d"},{"id":"e","earned":""}]
    return {"items":items,"observations":observed,"threshold_percent":"70","places":2,"mode":"half_even"}
class Tests(unittest.TestCase):
    def test_mixed(self):
        a=audit(sample());s=a["summary"]
        self.assertEqual([r["status"] for r in a["items"]],["observed","observed","null","missing","blank","absent"])
        self.assertEqual((s["observed_items"],s["total_items"],s["observed_weight"],s["total_weight"],s["weight_coverage"],s["observed_score"]["percent_exact"],s["lower_percent"],s["upper_percent"],s["threshold_state"]),(2,6,5,12,"5/12","60","25","250/3","unresolved"))
        self.assertIsNone(a["items"][2]["score"])
    def test_bounds(self):
        a={"items":[{"id":f"i{i:03}","maximum":10,"weight":i+1} for i in range(500)],"observations":[{"id":f"i{i:03}","earned":10} for i in range(500)],"threshold_percent":"100","places":0,"mode":"half_up"}
        b=audit(a);self.assertEqual(b["summary"]["threshold_state"],"guaranteed_meets");self.assertEqual(b["summary"]["total_weight"],125250)
        a["items"].reverse();a["observations"].reverse();self.assertEqual(audit(a),b)
        a["observations"]=[{"id":i["id"],"earned":0} for i in a["items"]];self.assertEqual(audit(a)["summary"]["threshold_state"],"guaranteed_below")
        a["observations"]=[];self.assertIsNone(audit(a)["summary"]["observed_score"])
        a["items"]=[];self.assertIsNone(audit(a)["summary"]["lower_percent"])
    def test_aggregate_precision_bound(self):
        primes=[];k=1000000007
        while len(primes)<500:
            if all(k%d for d in range(3,math.isqrt(k)+1,2)):primes.append(k)
            k+=2
        a={"items":[{"id":f"x{i:03}","maximum":p,"weight":1} for i,p in enumerate(primes)],"observations":[{"id":f"x{i:03}","earned":1} for i in range(500)],"threshold_percent":"1","places":6,"mode":"half_even"}
        with self.assertRaisesRegex(ValueError,"exact aggregate exceeds 1000-digit bound"):audit(a)
    def test_refusals(self):
        cases=[]
        a=sample();a["items"][0]["weight"]=0;cases.append(a)
        a=sample();a["items"].append(a["items"][0]);cases.append(a)
        a=sample();a["observations"].append(a["observations"][0]);cases.append(a)
        a=sample();a["observations"][0]["id"]="x";cases.append(a)
        a=sample();a["threshold_percent"]="101";cases.append(a)
        a=sample();a["observations"][0]["earned"]=float("nan");cases.append(a)
        for a in cases:
            with self.assertRaises(ValueError):audit(a)
        a=sample();a["observations"][0]["earned"]=True;self.assertEqual(audit(a)["items"][0]["status"],"invalid")
if __name__=="__main__":unittest.main()
