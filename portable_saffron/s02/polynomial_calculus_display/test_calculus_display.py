import unittest
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from calculus_display import display,units
def d(c,a,b,p=2,m="half_even"):return dict(coefficients=c,bounds=[a,b],places=p,mode=m)
class Display(unittest.TestCase):
    def test_decimal(self):
        with localcontext() as ctx:
            ctx.prec=100
            for n in range(-10,11):
                for den in range(1,18):
                    for p in (0,3,18):
                        for m,rm in (("half_even",ROUND_HALF_EVEN),("half_up",ROUND_HALF_UP)):
                            self.assertEqual(units(F(n,den),p,m),int((Decimal(n)/Decimal(den)*10**p).quantize(Decimal(1),rounding=rm)))
    def test_reconcile(self):
        r=display(d(["1/3","2/3","1"],"0","1"));self.assertEqual(r["integral_reconciliation"],dict(independent_sum_display="0.99",rounded_exact_display="1.00",display_sum_minus_rounded_exact="-1/100"))
    def test_signed(self):
        r=display(d(["1/2"],"1","0",0,"half_up"));self.assertEqual(r["metrics"]["signed_integral"],dict(display="-1",display_minus_exact="-1/2"))
    def test_tiny(self):
        r=display(d(["-100000000000","1"],"100000000000","100000000000.000000000001",18));self.assertEqual(r["metrics"]["signed_integral"]["display"],"0.000000000000000000");self.assertNotEqual(r["metrics"]["signed_integral"]["display_minus_exact"],"0")
    def test_refuse(self):
        for p,m in ((True,"half_even"),(-1,"half_up"),(19,"half_even"),(2,"floor")):
            with self.assertRaises(ValueError):display(d(["1"],"0","1",p,m))
if __name__=="__main__":unittest.main()
