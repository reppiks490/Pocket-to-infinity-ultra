import unittest
from pack_plan import plan
def req(need="2.5",stock="0.4",size="0.3",batches=2):
    return {"per_batch":need,"batches":batches,"available":stock,"pack_size":size}
class Tests(unittest.TestCase):
    def test_exact_and_tiny(self):
        cases=[
            (req(),("5","23/5",16,"24/5","1/5")),
            (req("0.1","0","0.03",1),("1/10","1/10",4,"3/25","1/50")),
            (req("0.30000000000000000001","0","0.1",1),("30000000000000000001/100000000000000000000","30000000000000000001/100000000000000000000",4,"2/5","9999999999999999999/100000000000000000000")),
            (req("0.3","0","0.1",1),("3/10","3/10",3,"3/10","0")),
            (req("0.2","1","0.5",1),("1/5","0",0,"0","4/5"))]
        for a,e in cases:
            r=plan(a);self.assertEqual(tuple(r[k] for k in ("required","shortfall","packs","pack_quantity","remaining")),e)
    def test_zero_and_minimality(self):
        self.assertEqual(plan(req("5","0","2",0))["packs"],0)
        for i in range(0,101):
            r=plan(req(str(i), "0","7",1));p=r["packs"]
            self.assertGreaterEqual(7*p,i)
            if p:self.assertLess(7*(p-1),i)
    def test_refusals(self):
        for a in (req("-1"),req("1","-0.5"),req("1","0","0"),req("1","0","1",True),req("1","0","1",100001),req("1e-3"),req(1.0),req("1","0","0.1234567890123456789012345678901")):
            with self.subTest(a=a),self.assertRaises(ValueError):plan(a)
if __name__=="__main__":unittest.main()
