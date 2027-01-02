import unittest,random
from fractions import Fraction as F
from sturm_count import evaluate
def mul(p,q):
 a=[F(0)]*(len(p)+len(q)-1)
 for i,x in enumerate(p):
  for j,y in enumerate(q):a[i+j]+=x*y
 return a
class T(unittest.TestCase):
 def test_factored(self):
  r=random.Random(5071)
  for i in range(256):
   roots=[F(r.randint(-3,3),r.randint(1,3)) for _ in range(r.randint(0,6))]
   p=[F(r.choice([-2,-1,1,2]))]
   for x in roots:p=mul(p,[-x,F(1)])
   for _ in range(r.randint(0,(8-len(roots))//2)):
    b=F(r.randint(-2,2));p=mul(p,[b*b+1,-2*b,F(1)])
   lo,hi=sorted([F(r.randint(-19,-1),5),F(r.randint(1,19),5)])
   if lo in roots:lo-=F(1,7)
   if hi in roots:hi+=F(1,7)
   z=evaluate(dict(coefficients=list(map(str,p)),lo=str(lo),hi=str(hi)))
   self.assertEqual(z["distinct_real_roots"],sum(lo<x<hi for x in set(roots)));self.assertEqual(z["lo_variations"]-z["hi_variations"],z["distinct_real_roots"]);self.assertEqual(z["degree"],len(p)-1)
 def test_refuse(self):
  for a in ({},dict(coefficients=["0"],lo="-1",hi="1"),dict(coefficients=["1","0"],lo="-1",hi="1"),dict(coefficients=["0","1"],lo="0",hi="1"),dict(coefficients=["1"],lo="2",hi="1"),dict(coefficients=["1"]*10,lo="0",hi="1"),dict(coefficients=[False],lo="-1",hi="1"),dict(coefficients=["1/0"],lo="-1",hi="1")):
   with self.assertRaises(ValueError):evaluate(a)
if __name__=="__main__":unittest.main()
