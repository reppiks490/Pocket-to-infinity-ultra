import unittest,random
from fractions import Fraction as F
from math import prod
from polynomial_resultant import evaluate
def coeff(roots,c):
 a=[F(c)]
 for r in roots:
  b=[F(0)]*(len(a)+1)
  for i,v in enumerate(a):b[i]-=r*v;b[i+1]+=v
  a=b
 return list(map(str,a))
class T(unittest.TestCase):
 def test_roots(self):
  r=random.Random(50568)
  for _ in range(256):
   A=[F(r.randint(-5,5),r.randint(1,4)) for i in range(r.randint(0,6))];B=[F(r.randint(-5,5),r.randint(1,4)) for i in range(r.randint(0,6))]
   c=F(r.choice([-2,-1,1,2]));d=F(r.choice([-3,-1,1,3]))
   p,q=coeff(A,c),coeff(B,d);expected=c**len(B)*d**len(A)*prod((a-b for a in A for b in B),start=F(1))
   z=evaluate(dict(left=p,right=q));self.assertEqual(F(z["resultant"]),expected);self.assertEqual(z["common_root_over_algebraic_closure"],not expected)
   self.assertEqual(F(evaluate(dict(left=q,right=p))["resultant"]),(-1)**(len(A)*len(B))*expected)
 def test_refusal(self):
  for x in ({},{"left":["0"],"right":["1"]},{"left":["1","0"],"right":["1"]},{"left":["1"]*10,"right":["1"]},{"left":[1],"right":["1"]},{"left":["1/0"],"right":["1"]},{"left":["0.5"],"right":["1"]}):
   with self.assertRaises(ValueError):evaluate(x)
if __name__=="__main__":unittest.main()
