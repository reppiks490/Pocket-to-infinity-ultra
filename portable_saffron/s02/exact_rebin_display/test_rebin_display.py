import unittest
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP,ROUND_FLOOR,ROUND_CEILING
from rebin_display import display,interval
def d(a,b,m,p=2,mode="half_even"):return dict(source_edges=a,target_edges=b,mass=m,places=p,mode=mode)
class Display(unittest.TestCase):
    def test_decimal(self):
        with localcontext() as c:
            c.prec=100
            for n in range(21):
                for den in range(1,18):
                    for p in (0,3,18):
                        a=F(n,den);b=a+F(1,den);q=Decimal(1).scaleb(-p)
                        aa=Decimal(a.numerator)/Decimal(a.denominator);bb=Decimal(b.numerator)/Decimal(b.denominator)
                        for mode,rm in (("half_even",ROUND_HALF_EVEN),("half_up",ROUND_HALF_UP)):
                            r=interval(str(a),str(b),p,mode);self.assertEqual(Decimal(r["outward_lower"]),aa.quantize(q,rounding=ROUND_FLOOR));self.assertEqual(Decimal(r["outward_upper"]),bb.quantize(q,rounding=ROUND_CEILING))
                            x,y=aa.quantize(q,rounding=rm),bb.quantize(q,rounding=rm)
                            self.assertEqual(r["certified_nearest"],format(x,"f") if x==y else None)
    def test_certified(self):
        self.assertEqual(interval("1/1000","2/1000",2,"half_even")["certified_nearest"],"0.00")
        self.assertIsNone(interval("1/1000","6/1000",2,"half_even")["certified_nearest"])
    def test_exact(self):
        r=display(d(["0","1"],["0","1"],["1/3"]));v=r["target_bins"][0]["display"];self.assertEqual((v["outward_lower"],v["outward_upper"],v["certified_nearest"]),("0.33","0.34","0.33"))
    def test_unbounded(self):
        r=interval("1/3",None,2,"half_up");self.assertIsNone(r["outward_upper"]);self.assertIsNone(r["certified_nearest"])
    def test_refuse(self):
        for p,m in ((True,"half_even"),(-1,"half_up"),(19,"half_even"),(2,"floor")):
            with self.assertRaises(ValueError):display(d(["0","1"],["0","1"],["1"],p,m))
if __name__=="__main__":unittest.main()
