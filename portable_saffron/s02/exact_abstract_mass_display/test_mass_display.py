import unittest
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from mass_display import display,units
def t(v,p=2,m="half_even"):return dict(rows=[str(i) for i in range(len(v))],columns=[str(i) for i in range(len(v[0]))],values=v,places=p,mode=m)
class Display(unittest.TestCase):
    def test_round(self):
        with localcontext() as c:
            c.prec=100
            for n in range(-10,11):
                for d in range(1,18):
                    for p in (0,2,18):
                        for m,rm in (("half_even",ROUND_HALF_EVEN),("half_up",ROUND_HALF_UP)):
                            self.assertEqual(units(F(n,d),p,m),int((Decimal(n)/Decimal(d)*10**p).quantize(Decimal(1),rounding=rm)))
    def test_reconciliation(self):
        r=display(t([["1/3","1/3","1/3"]]))
        self.assertEqual(r["row_reconciliation"]["0"]["mass_display_minus_rounded_total"],"-1/100")
        self.assertEqual(r["row_reconciliation"]["0"]["reference_display_minus_rounded_total"],"-1/100")
    def test_signed(self):
        r=display(t([["1","0"],["0","1"]],0,"half_up"));self.assertEqual(r["cells"][1]["difference_display"],{"display":"-1","display_minus_exact":"-1/2"})
    def test_zero(self):
        r=display(t([["0"]]));self.assertIsNone(r["cells"][0]["reference_display"]);self.assertIsNone(r["row_reconciliation"]["0"]["reference_display_sum"])
    def test_refuse(self):
        for p,m in ((True,"half_even"),(-1,"half_up"),(19,"half_even"),(2,"floor")):
            with self.assertRaises(ValueError):display(t([["1"]],p,m))
if __name__=="__main__":unittest.main()
