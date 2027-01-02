import unittest,json
from pathlib import Path
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from revision_ratios import *
class Tests(unittest.TestCase):
 def test_reference(self):
    with localcontext() as c:
      c.prec=100
      for d in (1,8,256,4096):
       for n in (0,d//2,1,d):
        for p in (0,1,40):
         for m,r in [('half-even',ROUND_HALF_EVEN),('half-up',ROUND_HALF_UP)]:
          self.assertEqual(Decimal(ratio(n,d,p,m)['display']),(Decimal(n)*100/d).quantize(Decimal(1).scaleb(-p),rounding=r))
 def test_composition(self):
    a=report(json.loads(Path('example.json').read_text()))['ratios']
    self.assertEqual(a['retained_original_rows']['exact_fraction'],'2/3');self.assertEqual(a['shared_identity_union']['exact_fraction'],'1/2');self.assertEqual(a['changed_shared_cells']['exact_fraction'],'1/4')
 def test_undefined_and_rounding(self):
    self.assertIsNone(ratio(0,0,2,'half-even')['display'])
    a=ratio(1,4096,0,'half-even');self.assertTrue(a['rounded_zero']);self.assertFalse(a['actual_zero'])
 def test_refuse(self):
    for p,m in [(True,'half-even'),(41,'half-up'),(0,'near')]:
        with self.assertRaises(ValueError):report(dict(comparison={},places=p,mode=m))
if __name__=='__main__':unittest.main()
