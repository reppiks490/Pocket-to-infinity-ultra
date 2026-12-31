import random, unittest
from contributor_order_compare import compare
def claim(s,scope,c):return {"source":s,"work":"Work-1","scope":scope,"contributors":c}
def task(l,r):return {"left":l,"right":r}
class Tests(unittest.TestCase):
    def test_random(self):
        rng=random.Random(384)
        labels=["C"+str(i) for i in range(12)]
        count=0
        for _ in range(256):
            l=rng.sample(labels,rng.randrange(13));r=rng.sample(labels,rng.randrange(13))
            ls=rng.choice(("complete","partial"));rs=rng.choice(("complete","partial"))
            a=task(claim("S1",ls,l),claim("S2",rs,r));out=compare(a)
            # Explicit direction of each shared unordered pair; independent of implementation's index map.
            pairs=lambda seq:{(x,y) for i,x in enumerate(seq) for y in seq[i+1:]}
            inv=len(pairs(l)&{(y,x) for x,y in pairs(r)})
            diff=inv or (ls=="complete" and any(x not in l for x in r)) or (rs=="complete" and any(x not in r for x in l))
            expect="literal_disagreement" if diff else "complete_order_agreement" if ls==rs=="complete" else "compatible_partial_claims"
            self.assertEqual(out["status"],expect);self.assertEqual(out["inversions"],inv)
            self.assertEqual(out["left_only"],[x for x in l if x not in r]);self.assertEqual(out["right_only"],[x for x in r if x not in l])
            self.assertEqual((out["left"],out["right"]),(a["left"],a["right"]));count+=1
        print("Independent claim comparisons:",count)
    def test_controls(self):
        self.assertEqual(compare(task(claim("S1","unknown",None),claim("S2","complete",[])))["status"],"unknown")
        self.assertEqual(compare(task(claim("S1","complete",[]),claim("S2","complete",[])))["status"],"complete_order_agreement")
        self.assertEqual(compare(task(claim("S1","complete",["A","B"]),claim("S2","partial",["B"])))["status"],"compatible_partial_claims")
        self.assertEqual(compare(task(claim("S1","complete",["A","B"]),claim("S2","partial",["B","A"])))["status"],"literal_disagreement")
        v=["C"+str(i) for i in range(128)]
        self.assertEqual(compare(task(claim("S1","complete",v),claim("S2","complete",v[::-1])))["inversions"],8128)
    def test_refusals(self):
        l=claim("S1","complete",["A"]);r=claim("S2","complete",["A"])
        bad=[None,{},task(l,l),task(l,{**r,"work":"other"}),task(l,claim("S2","unknown",[])),task(l,claim("S2","partial",None)),task(l,claim("S2","complete",["A","A"])),task(l,claim("S2","partial",["a b"])),task(l,claim("S2","complete",["C"+str(i) for i in range(129)])),task(l,{"work":"Work-1","source":"S2","scope":"guess","contributors":[]})]
        for x in bad:
            with self.assertRaises(ValueError):compare(x)
        print("Refusals:",len(bad))
if __name__=="__main__":unittest.main()
