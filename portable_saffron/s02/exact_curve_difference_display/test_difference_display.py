import unittest
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from difference_display import display,units
def d(a,b,p=2,m="half_even"):return dict(left=[list(map(str,x)) for x in a],right=[list(map(str,x)) for x in b],places=p,mode=m)
class Display(unittest.TestCase):
    def test_decimal(self):
        with localcontext() as c:
            c.prec=100
            for n in range(-10,11):
                for den in range(1,18):
                    for p in (0,3,18):
                        for m,rm in (("half_even",ROUND_HALF_EVEN),("half_up",ROUND_HALF_UP)):
                            self.assertEqual(units(F(n,den),p,m),int((Decimal(n)/Decimal(den)*10**p).quantize(Decimal(1),rounding=rm)))
    def test_reconcile(self):
        r=display(d([(0,"1/3"),(1,"1/3"),(2,"1/3"),(3,"1/3")],[(0,0),(3,0)]))
        self.assertEqual(r["area_reconciliation"]["absolute_area"],{"independent_display_sum":"0.99","rounded_exact_total":"1.00","display_sum_minus_rounded_total":"-1/100"})
    def test_point(self):
        r=display(d([(0,0),(1,0)],[(1,"1/3"),(2,0)]))
        self.assertIsNone(r["metrics"]["signed_area"]);self.assertEqual(r["point_display"]["difference"]["display"],"-0.33")
    def test_crossing(self):
        r=display(d([(0,-1),(2,1)],[(0,0),(2,0)]))
        self.assertEqual(r["segments"][0]["display"]["interior_crossing"]["display"],"1.00")
        self.assertEqual(r["metrics"]["absolute_area"]["display"],"1.00")
    def test_refuse(self):
        for p,m in ((True,"half_even"),(-1,"half_up"),(19,"half_even"),(2,"floor")):
            with self.assertRaises(ValueError):display(d([(0,0),(1,1)],[(0,1),(1,0)],p,m))
if __name__=="__main__":unittest.main()
