import unittest
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from fractions import Fraction as F
from linear_contrast_display import display,cell,units,reconcile
def d(p=0,m='half_even'):return dict(rows=[{'id':'A','value':'1/2'},{'id':'B','value':'1/2'}],contrasts=[{'id':'C','weights':{'A':'1','B':'1'}}],places=p,mode=m)
class Display(unittest.TestCase):
    def test_sum_difference(self):
        x=display(d())['contrasts'][0];self.assertEqual(x['reconciliation']['display_sum_minus_rounded_exact'],'-1');self.assertEqual(x['display']['total']['display'],'1')
        self.assertEqual(display(d(0,'half_up'))['contrasts'][0]['reconciliation']['display_sum_minus_rounded_exact'],'1')
    def test_negative(self):
        self.assertEqual(cell('-5/2',0,'half_even')['display'],'-2');self.assertEqual(cell('-5/2',0,'half_up')['display'],'-3')
    def test_decimal(self):
        with localcontext() as ctx:
            ctx.prec=80
            for n in range(-20,21):
                for den in (2,3,7,10,25,99):
                    for p in (0,2,18):
                        for m,rounding in [('half_even',ROUND_HALF_EVEN),('half_up',ROUND_HALF_UP)]:
                            self.assertEqual(units(F(n,den),p,m),int((Decimal(n)*Decimal(10)**p/Decimal(den)).quantize(Decimal(1),rounding=rounding)))
    def test_unknown(self):
        self.assertIsNone(cell(None,2,'half_even'));self.assertIsNone(reconcile([None,'1'],2,'half_even','1'))
    def test_refusals(self):
        for p,m in [(-1,'half_even'),(19,'half_even'),(True,'half_even'),(0,'bad')]:
            with self.assertRaises(ValueError):display(d(p,m))
