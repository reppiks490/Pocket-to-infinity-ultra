import unittest
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from product_display import display,units,cell
class Display(unittest.TestCase):
    def test_ties(self):
        for value,want_even,want_up in [(F(1,2),0,1),(F(-1,2),0,-1),(F(5,2),2,3),(F(-5,2),-2,-3)]:
            self.assertEqual(units(value,0,"half_even"),want_even);self.assertEqual(units(value,0,"half_up"),want_up)
    def test_oracle(self):
        with localcontext() as c:
            c.prec=100
            for n in range(-12,13):
                for d in range(1,18):
                    for p in (0,3,18):
                        for m,rm in (("half_even",ROUND_HALF_EVEN),("half_up",ROUND_HALF_UP)):
                            self.assertEqual(units(F(n,d),p,m),int((Decimal(n)/Decimal(d)*10**p).quantize(Decimal(1),rounding=rm)))
    def test_sum_difference(self):
        r=display(dict(left=["1/3","1/3","1/3"],right=["1"],places=2,mode="half_even"))
        self.assertEqual((r["independent_display_sum"],r["rounded_exact_total"],r["display_sum_minus_rounded_total"]),("0.99","1.00","-1/100"))
    def test_negative_zero(self):
        self.assertEqual(cell(F(-1,100),1,"half_even")["display"],"0.0")
        self.assertEqual(cell(F(-1,100),1,"half_even")["display_minus_exact"],"1/100")
    def test_refuse(self):
        for p,m in ((True,"half_up"),(-1,"half_up"),(19,"half_even"),(2,"floor")):
            with self.assertRaises(ValueError):display(dict(left=["1"],right=["1"],places=p,mode=m))
if __name__=="__main__":unittest.main()
