import random, unittest
from fractions import Fraction as F
from interval_depth_ledger import total
def row(i,s,e,u,v):return {"id":"I"+str(i),"series":"Synthetic","start":s,"end":e,"unit":u,"depth":v}
def arg(rows,hi=60):return {"start_second":0,"end_second":hi,"series":"Synthetic","intervals":rows}
class Tests(unittest.TestCase):
    def test_random(self):
        rng=random.Random(1738)
        for _ in range(192):
            grid=[None]*60;amount=F();rows=[];i=0;z=0
            while i<60:
                e=min(60,i+rng.randint(1,7))
                state=rng.choice(["gap","null","known"])
                if state!="gap":
                    unit=rng.choice(["mm","in"]);depth=None if state=="null" else str(rng.randrange(100)/10)
                    rows.append(row(i,i,e,unit,depth))
                    for j in range(i,e):grid[j]=state
                    if depth is not None:amount+=F(depth)*F(254 if unit=="in" else 10,10);z+=F(depth)==0
                i=e
            r=total(arg(rows[::-1]))
            self.assertEqual((r["observed_seconds"],r["null_seconds"],r["gap_seconds"]),(grid.count("known"),grid.count("null"),grid.count(None)))
            self.assertEqual(r["known_depth_mm"],str(amount) if "known" in grid else None)
            self.assertEqual(r["zero_intervals"],z);self.assertEqual(r["complete"],all(x=="known" for x in grid))
            self.assertEqual(r,total(arg(rows)))
        print("Independent interval cases:",192)
    def test_known(self):
        r=total(arg([row(0,0,10,"in","1"),row(1,10,20,"mm","0"),row(2,20,30,"mm",None)],40))
        self.assertEqual((r["known_depth_mm"],r["observed_seconds"],r["null_seconds"],r["gap_seconds"],r["zero_intervals"]),("127/5",20,10,10,1))
        self.assertIsNone(total(arg([]))["known_depth_mm"])
        self.assertEqual(total(arg([row(0,0,60,"mm","0")]))["known_depth_mm"],"0")
    def test_refusals(self):
        a=row(0,0,10,"mm","1")
        bad=[None,{},arg([a,a]),arg([a,row(1,9,20,"mm","2")]),arg([row(0,0,61,"mm","0")]),arg([row(0,0,10,"cm","1")]),arg([row(0,0,10,"mm","-1")]),arg([row(0,0,10,"mm",True)]),arg([{**a,"series":"Other"}]),arg([row(0,True,10,"mm","1")]),arg([row(0,0,10,"mm","1e2")]),arg([row(0,0,10,"mm","0.0000001")])]
        for x in bad:
            with self.assertRaises(ValueError):total(x)
        print("Refusals:",len(bad))
if __name__=="__main__":unittest.main()
