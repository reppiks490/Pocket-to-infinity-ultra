import unittest,random
from fractions import Fraction as F
from polynomial_bezout import evaluate
def mul(a,b):return [sum(a[i]*b[k-i] for i in range(len(a)) if 0<=k-i<len(b)) for k in range(len(a)+len(b)-1)]
def at(p,x):return sum(v*x**i for i,v in enumerate(p))
class T(unittest.TestCase):
 def test_constructed(self):
  rng=random.Random(5084)
  for _ in range(320):
   roots=rng.sample(list(range(-5,6)),6);g=[F(1)]
   for x in roots[:rng.randrange(3)]:g=mul(g,[F(-x),F(1)])
   a=mul(g,mul([F(-roots[2]),F(1)],[F(-roots[3]),F(1)]));b=mul(g,mul([F(-roots[4]),F(1)],[F(-roots[5]),F(1)]))
   sa,sb=F(rng.choice([-2,1,3]),3),F(rng.choice([-3,2,4]),2);a=[x*sa for x in a];b=[x*sb for x in b]
   z=evaluate(dict(left_ascending=list(map(str,a)),right_ascending=list(map(str,b))));G,U,V=[list(map(F,z[k])) for k in ("gcd_ascending","left_witness_ascending","right_witness_ascending")]
   self.assertEqual(G,g)
   for x in map(F,range(-6,7)):self.assertEqual(at(U,x)*at(a,x)+at(V,x)*at(b,x),at(g,x))
 def test_zero(self):
  z=evaluate(dict(left_ascending=["0"],right_ascending=["-2","-2"]));self.assertEqual(z["gcd_ascending"],["1","1"]);self.assertEqual(z["right_witness_ascending"],["-1/2"])
 def test_invalid(self):
  b=dict(left_ascending=["1"],right_ascending=["0"])
  for x in ({},dict(b,left_ascending=["0"]),dict(b,left_ascending=[]),dict(b,left_ascending=["1"]*10),dict(b,left_ascending=[0]),dict(b,left_ascending=["1/0"]),dict(b,left_ascending=["100000000"]),dict(b,extra=1)):
   with self.assertRaises(ValueError):evaluate(x)
