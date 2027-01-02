import unittest
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from budget_delta import *
class Tests(unittest.TestCase):
 def test_decimal(self):
    with localcontext() as c:
      c.prec=100
      for n in (-250001,-1,0,1,250001):
       for d in (1,8,250000):
        for p in (0,1,40):
         for m,r in [('half-even',ROUND_HALF_EVEN),('half-up',ROUND_HALF_UP)]:
          self.assertEqual(Decimal(display(n,d,p,m)['display']),(Decimal(n)*100/d).quantize(Decimal(1).scaleb(-p),rounding=r))
 def test_signed_zero(self):
    a=display(-1,250000,0,'half-even');self.assertTrue(a['rounded_zero']);self.assertFalse(a['actual_zero']);self.assertEqual(a['display'],'0')
    self.assertIsNone(display(0,0,0,'half-even'))
 def test_cancellation(self):
    b=dict(header_units=0,row_units=[1000,1000],row_limit=1,unit_limit=1000)
    def part(p,v):return dict(part=p,start=p-1,end_exclusive=p,data_rows=1,literal_units=v)
    d={'input':{'budget':b,'observed_parts':[part(1,999),part(2,1001)]},'places':0,'mode':'half-even'}
    a=report(d);self.assertEqual(a['known_delta'],0);self.assertFalse(a['reconciliation']['feasible_ordered']);self.assertEqual([x['delta'] for x in a['deltas']],[-1,1])
    d['input']['observed_parts']=[dict(part=1,start=9,end_exclusive=10,data_rows=1,literal_units=1)]
    a=report(d);self.assertIsNone(a['known_delta']);self.assertIsNone(a['deltas'][0]['delta'])
 def test_refusal(self):
    for p,m in [(True,'half-even'),(41,'half-up'),(1,'near')]:
        with self.assertRaises(ValueError):report(dict(input={},places=p,mode=m))
if __name__=='__main__':unittest.main()
