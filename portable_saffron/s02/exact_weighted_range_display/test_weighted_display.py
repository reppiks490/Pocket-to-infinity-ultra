import unittest
from weighted_display import presentation,evaluate
class Tests(unittest.TestCase):
 def test_signed_enclosure(self):
  r=presentation('-1/3','2/3',1,'half_even');self.assertEqual((r['outward_minimum'],r['outward_maximum']),('-0.4','0.7'));self.assertIsNone(r['certified_display'])
 def test_ties(self):
  self.assertEqual(presentation('1/2','1/2',0,'half_even')['certified_display'],'0')
  self.assertEqual(presentation('-1/2','-1/2',0,'half_up')['certified_display'],'-1')
 def test_certified(self):
  r=presentation('1/10','1/5',0,'half_even');self.assertEqual(r['certified_display'],'0')
  self.assertEqual((r['outward_minimum'],r['outward_maximum']),('0','1'))
 def test_undefined(self):
  self.assertEqual(presentation(None,None,3,'half_up')['display_status'],'undefined')
 def test_invalid(self):
  for p,m in [(True,'half_even'),(-1,'half_even'),(33,'half_up'),(2,'other')]:
   with self.assertRaises(ValueError):presentation('0','1',p,m)
if __name__=='__main__':unittest.main()
