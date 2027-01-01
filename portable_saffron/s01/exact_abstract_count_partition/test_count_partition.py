import unittest
from count_partition import evaluate
def label(x,p=0,m='half_even'):return dict(display=x,places=p,mode=m)
def go(n,labels):
 return evaluate(dict(denominator=n,categories=[dict(id=str(i),label=x) for i,x in enumerate(labels)]))
class Tests(unittest.TestCase):
 def test_compatible(self):
  r=go(1000,[label('34'),label('33'),label('33')]);self.assertTrue(r['compatible'])
  self.assertEqual((r['independent_minimum_sum'],r['independent_maximum_sum']),(987,1013))
 def test_tightening(self):
  r=go(1000,[label('99'),label('0'),label('0')]);self.assertTrue(r['compatible'])
  self.assertEqual(r['categories'][0]['partition_minimum'],990);self.assertEqual(r['categories'][0]['partition_maximum'],994)
 def test_disjoint(self):
  self.assertFalse(go(100,[label('30'),label('30')])['compatible'])
  self.assertFalse(go(3,[label('50'),label('50')])['compatible'])
 def test_maximum(self):
  r=go(10**9,[label('0')]*63+[label('100')]);self.assertTrue(r['compatible']);self.assertEqual(r['declared'],64)
 def test_schema(self):
  for n,rs in [(0,[]),(1,[]),(1,[dict(id='a',label=label('100'))]*2),(1,[dict(id=[],label=label('100'))])]:
   with self.assertRaises(ValueError):evaluate(dict(denominator=n,categories=rs))
if __name__=='__main__':unittest.main()
