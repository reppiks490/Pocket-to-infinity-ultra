import unittest
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from budget_display import percent,report
class Tests(unittest.TestCase):
    def test_oracle(self):
        with localcontext() as ctx:
            ctx.prec=100
            for d in (1,8,127,250000):
                for n in (0,d//2,d-1,d):
                    for p in (0,1,2,40):
                        for m,r in [('half-even',ROUND_HALF_EVEN),('half-up',ROUND_HALF_UP)]:
                            v=percent(n,d,p,m)
                            self.assertEqual(Decimal(v['display']),(Decimal(n)*100/d).quantize(Decimal(1).scaleb(-p),rounding=r))
    def test_tie(self):
        self.assertEqual(percent(1,8,0,'half-even')['display'],'12')
        self.assertEqual(percent(1,8,0,'half-up')['display'],'13')
    def test_false_full(self):
        v=percent(249999,250000,0,'half-even')
        self.assertTrue(v['rounded_full']);self.assertFalse(v['actual_full']);self.assertEqual(v['slack'],1)
    def test_composition(self):
        d={'header_units':1,'row_units':[0,9,9],'row_limit':2,'unit_limit':10}
        a=report(dict(budget=d,places=2,mode='half-even'))
        self.assertEqual(a['plan']['part_count'],2);self.assertEqual(a['header_overhead']['exact'],'10')
        self.assertEqual(a['utilization'][0]['units']['exact'],'100')
    def test_zero_and_refusals(self):
        d={'header_units':0,'row_units':[0],'row_limit':1,'unit_limit':10}
        self.assertIsNone(report(dict(budget=d,places=0,mode='half-up'))['header_overhead'])
        for p,m in [(True,'half-even'),(41,'half-even'),(-1,'half-up'),(0,'nearest')]:
            with self.assertRaises(ValueError):report(dict(budget=d,places=p,mode=m))
if __name__=='__main__':unittest.main()
