import unittest,random
from fractions import Fraction as F
from squarefree import evaluate
def mul(a,b):
 c=[F(0)]*(len(a)+len(b)-1)
 for i,x in enumerate(a):
  for j,y in enumerate(b):c[i+j]+=x*y
 return c
class T(unittest.TestCase):
 def test_constructed(self):
  rng=random.Random(5079)
  for _ in range(320):
   roots=rng.sample(list(range(-5,6)),rng.randrange(1,5));groups={};p=[F(1)]
   remaining=8
   for j,x in enumerate(roots):
    k=rng.randrange(1,min(3,remaining-(len(roots)-j-1))+1);remaining-=k
    q=[F(-x),F(1)];groups[k]=mul(groups.get(k,[F(1)]),q)
    for i in range(k):p=mul(p,q)
   scale=F(rng.choice((-3,-1,1,3)),rng.randrange(1,5));p=[scale*x for x in p]
   z=evaluate(dict(coefficients_ascending=list(map(str,p))))
   self.assertEqual(F(z["leading_coefficient"]),scale)
   self.assertEqual({r["multiplicity"]:list(map(F,r["coefficients_ascending"])) for r in z["factors"]},groups)
 def test_complex_and_constant(self):
  self.assertEqual(evaluate(dict(coefficients_ascending=["1","0","2","0","1"]))["factors"],[dict(multiplicity=2,coefficients_ascending=["1","0","1"])])
  self.assertEqual(evaluate(dict(coefficients_ascending=["3","0"]))["factors"],[])
 def test_invalid(self):
  for a in ({},dict(coefficients_ascending=[]),dict(coefficients_ascending=["0"]),dict(coefficients_ascending=["1"]*10),dict(coefficients_ascending=[True]),dict(coefficients_ascending=["1/0"]),dict(coefficients_ascending=["1000000000"]),dict(coefficients_ascending=["1"],extra=0)):
   with self.assertRaises(ValueError):evaluate(a)
