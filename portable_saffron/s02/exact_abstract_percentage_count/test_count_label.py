import unittest
from count_label import evaluate
def go(n,x,p=0,m='half_even'):return evaluate(dict(denominator=n,label=dict(display=x,places=p,mode=m)))
class Tests(unittest.TestCase):
 def test_ties(self):
  self.assertEqual(go(8,'12')['minimum'],1)
  self.assertFalse(go(8,'12',0,'half_up')['compatible'])
  self.assertEqual(go(8,'13',0,'half_up')['minimum'],1)
 def test_endpoints(self):
  self.assertEqual(go(10**9,'0')['maximum'],5000000)
  self.assertEqual(go(10**9,'0',0,'half_up')['maximum'],4999999)
  self.assertEqual(go(10**9,'100')['minimum'],995000000)
 def test_impossible(self):
  self.assertIsNone(go(3,'50')['minimum'])
 def test_precision(self):
  r=go(3,'33.333333',6);self.assertEqual((r['minimum'],r['maximum'],r['possible_count_values']),(1,1,1))
 def test_refusals(self):
  for n,x,p in [(0,'0',0),(True,'0',0),(10**9+1,'0',0),(10,'101',0),(10,'-1',0),(10,'0',7),(10,'00',0)]:
   with self.subTest(n=n,x=x,p=p),self.assertRaises(ValueError):go(n,x,p)
if __name__=='__main__':unittest.main()
