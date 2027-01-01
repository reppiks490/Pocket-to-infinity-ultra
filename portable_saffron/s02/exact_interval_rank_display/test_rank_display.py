import unittest
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from rank_display import display,rounded
class Display(unittest.TestCase):
    def test_rounding(self):
        with localcontext() as c:
            c.prec=100
            for den in range(1,64):
                for num in range(den+1):
                    for p in (0,2,8):
                        for m,rm in (("half_even",ROUND_HALF_EVEN),("half_up",ROUND_HALF_UP)):
                            x=F(num,den);a=rounded(x,p,m)
                            b=int((Decimal(num)/Decimal(den)*10**p).quantize(Decimal(1),rounding=rm))
                            self.assertEqual(a,b)
    def test_ambiguous(self):
        r=display({"items":{"a":["0","2"],"b":["1","1"],"c":["1","1"]},"places":2,"mode":"half_even"})["items"]["a"]["strict_lower_fraction"]
        self.assertEqual((r["minimum"],r["maximum"],r["certified_nearest"]),("0","1",None))
    def test_outward(self):
        r=display({"items":{"a":["2","2"],"b":["1","1"],"c":["3","3"],"d":["4","4"]},"places":2,"mode":"half_even"})["items"]["a"]["strict_lower_fraction"]
        self.assertEqual((r["minimum"],r["outward_minimum"],r["outward_maximum"],r["certified_nearest"]),("1/3","0.33","0.34","0.33"))
    def test_singleton(self):
        self.assertIsNone(display({"items":{"a":["0","0"]},"places":2,"mode":"half_up"})["items"]["a"]["strict_lower_fraction"])
    def test_refuse(self):
        for p,m in [(True,"half_up"),(-1,"half_up"),(33,"half_up"),(2,"floor")]:
            with self.assertRaises(ValueError):display({"items":{"a":["0","0"]},"places":p,"mode":m})
if __name__=="__main__":unittest.main()
