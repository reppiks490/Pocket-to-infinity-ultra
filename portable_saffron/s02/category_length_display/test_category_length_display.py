import unittest
from fractions import Fraction as F
from category_length_display import evaluate,load
def d(a,p=2,m="half_even"):return {"categories":[{"id":k,"length":v} for k,v in a],"places":p,"mode":m}
class Display(unittest.TestCase):
    def test_thirds(self):
        r=evaluate(d([("c","1/3"),("a","1/3"),("b","1/3")]));self.assertEqual(r["total_display"],"1.00");self.assertEqual(r["independent_sum_display"],"0.99");self.assertEqual([x["display"] for x in r["categories"]],["0.33","0.34","0.33"])
    def test_ties(self):
        self.assertEqual(evaluate(d([("a","0.5")],0,"half_even"))["total_display"],"0")
        self.assertEqual(evaluate(d([("a","0.5")],0,"half_up"))["total_display"],"1")
    def test_zero(self):
        r=evaluate(d([("a","0"),("b","0")]));self.assertEqual(r["total_display"],"0.00");self.assertFalse(any(x["received_remainder"] for x in r["categories"]))
    def test_max(self):
        r=evaluate(d([(f"c{i:02}","1/3") for i in range(64)],12));self.assertEqual(sum(F(x["display"]) for x in r["categories"]),F(r["total_display"]));self.assertTrue(all(abs(F(x["display_minus_exact"]))<F(1,10**12) for x in r["categories"]))
    def test_refuse(self):
        for v in (d([("a","-1")]),d([("a","0"),("a","1")]),d([("a","1")],13),d([("a","1")],True),d([("a","1/0")])):
            with self.assertRaises(ValueError):evaluate(v)
        with self.assertRaises(ValueError):load('{"categories":[],"categories":[]}')
if __name__=="__main__":unittest.main()
