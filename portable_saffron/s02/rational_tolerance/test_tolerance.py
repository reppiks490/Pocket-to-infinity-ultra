import unittest
from fractions import Fraction as F
from tolerance import evaluate
class Tests(unittest.TestCase):
    def test_exact(self):
        r=evaluate({"value":"3/7","tolerance":"0","max_denominator":7})
        self.assertEqual((r["candidate"],r["denominator"]),("3/7",7))
    def test_coarse(self):
        r=evaluate({"value":"3/7","tolerance":"1/10","max_denominator":7})
        self.assertEqual(r["candidate"],"1/2")
    def test_infeasible(self):
        r=evaluate({"value":"3/7","tolerance":"0","max_denominator":6})
        self.assertIsNone(r["candidate"]); self.assertEqual(r["status"],"infeasible")
    def test_tie(self):
        self.assertEqual(evaluate({"value":"-1/2","tolerance":"1/2","max_denominator":1})["candidate"],"0")
    def test_oracle(self):
        for n in range(-8,9):
            for q in range(1,8):
                x=F(n,q)
                for t in (F(0),F(1,20),F(1,3)):
                    for b in (1,4,9):
                        r=evaluate({"value":str(x),"tolerance":str(t),"max_denominator":b})
                        c={F(k,d) for d in range(1,b+1) for k in range(n*d//q-4,n*d//q+5) if abs(F(k,d)-x)<=t}
                        e=min(c,key=lambda z:(z.denominator,abs(z-x),abs(z),z)) if c else None
                        self.assertEqual(r["candidate"],None if e is None else str(e))
    def test_bad(self):
        for v,t,b in [("1","-1",2),("1","1e-3",2),("1","0",True),("1/0","0",1),("1","0",4097),("1",0,1)]:
            with self.assertRaises(ValueError):evaluate({"value":v,"tolerance":t,"max_denominator":b})
if __name__=="__main__":unittest.main()
