import unittest,itertools
from fractions import Fraction as F
from polynomial_product import evaluate,load
def ev(a,x):return sum(F(v)*x**i for i,v in enumerate(a))
class Product(unittest.TestCase):
    def test_example(self):
        r=evaluate({"left":["1","2"],"right":["3","-1"]})
        self.assertEqual(r["coefficients"],["3","5","-2"]);self.assertEqual(r["term_counts"],[1,2,1])
    def test_zero(self):
        r=evaluate({"left":["0","0"],"right":["1","2"]})
        self.assertEqual(r["coefficients"],["0"]*3);self.assertIsNone(r["degree"])
    def test_eval_identity(self):
        for a,b in itertools.product([["1","2"],["0","-1","3/7"],["2/3","-4/5"]],repeat=2):
            d=evaluate({"left":a,"right":b})
            for x in map(F,("-3","0","1/2","1","2")):self.assertEqual(ev(d["coefficients"],x),ev(a,x)*ev(b,x))
            self.assertEqual(d["coefficients"],evaluate({"left":b,"right":a})["coefficients"])
    def test_max(self):
        r=evaluate({"left":["1"]*32,"right":["1"]*32})
        self.assertEqual(r["coefficients"],list(map(str,list(range(1,33))+list(range(31,0,-1)))))
        self.assertEqual(r["total_terms"],1024)
    def test_cancellation(self):
        r=evaluate({"left":["100000000000","1/999999999989","-100000000000"],"right":["1","1","1"]})
        self.assertEqual(r["coefficients"][2],"1/999999999989")
    def test_refusals(self):
        for d in [{},{"left":[],"right":["1"]},{"left":[True],"right":["1"]},{"left":["1/0"],"right":["1"]},{"left":["1"]*33,"right":["1"]},{"left":["1234567890123"],"right":["1"]}]:
            with self.assertRaises(ValueError):evaluate(d)
        with self.assertRaises(ValueError):load('{"left":[],"left":[]}')
if __name__=="__main__":unittest.main()
