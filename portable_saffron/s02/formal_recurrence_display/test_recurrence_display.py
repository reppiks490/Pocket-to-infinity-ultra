import unittest
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from fractions import Fraction as F
from recurrence_display import display,cell,units,reconcile
def c(p=0,m='half_even'):return dict(coefficients=['1/2','1/2'],seeds=['1','1'],bias='0',terms=3,places=p,mode=m)
class Display(unittest.TestCase):
    def test_sum_not_total(self):
        a=display(c());r=a['rows'][0]['reconciliation']
        self.assertEqual(r['independent_sum_display'],'0');self.assertEqual(r['rounded_exact_display'],'1');self.assertEqual(r['display_sum_minus_rounded_exact'],'-1')
        self.assertEqual(display(c(0,'half_up'))['rows'][0]['reconciliation']['display_sum_minus_rounded_exact'],'1')
    def test_signed(self):
        self.assertEqual(cell('-5/2',0,'half_even'),{'display':'-2','display_minus_exact':'1/2'})
        self.assertEqual(cell('-5/2',0,'half_up')['display'],'-3')
    def test_decimal_oracle(self):
        with localcontext() as ctx:
            ctx.prec=80
            for n in range(-20,21):
                for d in (2,3,7,10,25,99):
                    for p in (0,2,18):
                        for m,rounding in [('half_even',ROUND_HALF_EVEN),('half_up',ROUND_HALF_UP)]:
                            v=(Decimal(n)/Decimal(d))*Decimal(10)**p
                            self.assertEqual(units(F(n,d),p,m),int(v.quantize(Decimal(1),rounding=rounding)))
    def test_unknown(self):
        self.assertIsNone(cell(None,2,'half_even'));self.assertIsNone(reconcile([None,'1'],2,'half_even','1'))
    def test_refusals(self):
        for p,m in [(-1,'half_even'),(19,'half_even'),(True,'half_even'),(0,'bad')]:
            with self.assertRaises(ValueError):display(c(p,m))
