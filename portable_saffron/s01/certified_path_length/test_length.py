import unittest
from fractions import Fraction as F
from length_bounds import measure
def data(points,closed=False,digits=8):return dict(points=[dict(x=str(x),y=str(y)) for x,y in points],closed=closed,digits=digits)
class TestLength(unittest.TestCase):
 def test_exact(self):
  r=measure(data([(0,0),(3,4),(3,0)],True));self.assertEqual(r['lower'],'12');self.assertEqual(r['upper'],'12')
 def test_offset(self):
  k=10**18;r=measure(data([(k,k),(k+1,k+1)]));self.assertEqual(r['naive_float'],0);a,b=F(r['lower']),F(r['upper']);self.assertLess(a*a,2);self.assertGreater(b*b,2);self.assertLessEqual(b-a,F(1,10**8))
 def test_multiple(self):
  r=measure(data([(0,0),(1,1),(2,0),(3,1)],digits=0));a,b=F(r['lower']),F(r['upper']);self.assertLess(a*a,18);self.assertGreater(b*b,18);self.assertLessEqual(b-a,1)
 def test_reverse_and_scale(self):
  a=measure(data([(0,0),(2,2),(4,0)]));b=measure(data([(4,0),(2,2),(0,0)]));self.assertEqual((a['lower'],a['upper']),(b['lower'],b['upper']))
  r=measure(data([(0,0),(20,20),(40,0)]));self.assertLessEqual(F(r['lower']),10*F(a['upper']));self.assertGreaterEqual(F(r['upper']),10*F(a['lower']))
 def test_invalid(self):
  for d in [data([(0,0)]),data([(0,0),(0,0)]),data([(0,0),(1,1)],True),data([(0,0),(1,1)],digits=19),data([(0,0),('NaN',1)])]:
   with self.assertRaises(ValueError):measure(d)
if __name__=='__main__':unittest.main()
