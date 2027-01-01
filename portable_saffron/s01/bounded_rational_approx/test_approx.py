import unittest
from fractions import Fraction as F
from approx import evaluate
class Tests(unittest.TestCase):
    def test_simple(self):
        r=evaluate({"value":"3.14159","max_denominator":7})
        self.assertEqual((r["nearest"],r["lower"],r["upper"]),("22/7","3","22/7"))
    def test_exact(self):
        r=evaluate({"value":"-3/7","max_denominator":7})
        self.assertEqual([r[k] for k in ["nearest","lower","upper","error"]],["-3/7"]*3+["0"])
    def test_tie(self):
        self.assertEqual(evaluate({"value":"1/2","max_denominator":1})["nearest"],"0")
        self.assertEqual(evaluate({"value":"-1/2","max_denominator":1})["nearest"],"0")
    def test_precision(self):
        r=evaluate({"value":"1000000000000000000.25","max_denominator":4})
        self.assertEqual(r["nearest"],"4000000000000000001/4")
    def test_oracle(self):
        for n in range(-19,20):
            for q in range(1,11):
                for bound in (1,3,7,12):
                    x=F(n,q); r=evaluate({"value":str(x),"max_denominator":bound})
                    c={F(k,d) for d in range(1,bound+1) for k in range(n*d//q-1,n*d//q+3)}
                    expected=min(c,key=lambda z:(abs(z-x),z.denominator,abs(z),z))
                    self.assertEqual(F(r["nearest"]),expected)
                    self.assertEqual(F(r["lower"]),max(z for z in c if z<=x))
                    self.assertEqual(F(r["upper"]),min(z for z in c if z>=x))
    def test_maximum(self):
        r=evaluate({"value":"1/4097","max_denominator":4096})
        self.assertEqual((r["lower"],r["upper"],r["nearest"]),("0","1/4096","1/4096"))
    def test_refusals(self):
        for bad in [{"value":"1/0","max_denominator":1},{"value":"1e2","max_denominator":1},{"value":1,"max_denominator":1},{"value":"1","max_denominator":True},{"value":"1","max_denominator":4097},{"value":"1","max_denominator":0}]:
            with self.assertRaises(ValueError):evaluate(bad)
if __name__=="__main__":unittest.main()
