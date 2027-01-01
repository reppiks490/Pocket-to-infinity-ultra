import unittest
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from fractions import Fraction as F
from rank_agreement_display import root_display,display
class Display(unittest.TestCase):
    def test_sample(self):
        r=display(dict(pairs=[['1','1'],['1','2'],['2','3']],places=3,mode='half_even'))['agreement_display']
        self.assertEqual((r['outward_lower'],r['outward_upper'],r['nearest']),('0.866','0.867','0.866'))
    def test_signed_ties(self):
        for sign in (-1,1):
            r=root_display('1/4',sign,0,'half_even');self.assertTrue(r['midpoint_tie']);self.assertEqual(r['nearest'],'0')
            self.assertEqual(root_display('1/4',sign,0,'half_up')['nearest'],str(sign))
        r=root_display('3/4',-1,3,'half_even');self.assertEqual((r['outward_lower'],r['outward_upper']),('-0.867','-0.866'))
    def test_exact_and_unknown(self):
        self.assertEqual(root_display('1',1,18,'half_even')['nearest'],'1.000000000000000000')
        self.assertIsNone(root_display(None,None,2,'half_even'))
        self.assertTrue(root_display('0',0,2,'half_even')['exact_at_display'])
    def test_decimal(self):
        with localcontext() as ctx:
            ctx.prec=100
            for n in range(1,26):
                for den in (25,27,31,49):
                    for sign in (-1,1):
                        for p in (0,2,18):
                            for m,rounding in [('half_even',ROUND_HALF_EVEN),('half_up',ROUND_HALF_UP)]:
                                q=(Decimal(n)/Decimal(den)).sqrt()*sign
                                expected=q.quantize(Decimal(1).scaleb(-p),rounding=rounding)
                                self.assertEqual(Decimal(root_display(str(F(n,den)),sign,p,m)['nearest']),expected)
    def test_refusals(self):
        for a,s,p,m in [('2',1,2,'half_even'),('1',0,2,'half_even'),('0',1,2,'half_even'),('1',1,19,'half_even'),('1',1,2,'bad')]:
            with self.assertRaises(ValueError):root_display(a,s,p,m)
