import unittest,random
from fractions import Fraction as F
from rational_least_squares import evaluate
class T(unittest.TestCase):
 def test_constructed(self):
  rng=random.Random(5075)
  for i in range(320):
   m=rng.randrange(2,9);n=rng.randrange(1,9);r=rng.randrange(1,min(m,n)+1)
   # Orthogonal coordinate axes with known residual; later columns are combinations.
   perm=list(range(m));rng.shuffle(perm)
   A=[[F(0) for _ in range(n)] for _ in range(m)]
   for j in range(r):A[perm[j]][j]=F(rng.choice((-3,-1,1,3)),rng.randrange(1,4))
   for j in range(r,n):
    for k in range(r):A[perm[k]][j]=F(rng.randrange(-3,4),rng.randrange(1,4))
   b=[F(rng.randrange(-5,6),rng.randrange(1,4)) for _ in range(m)]
   z=evaluate(dict(matrix=[list(map(str,q)) for q in A],target=list(map(str,b))))
   proj=[b[k] if k in perm[:r] else F(0) for k in range(m)]
   self.assertEqual(list(map(F,z["projection"])),proj);self.assertEqual(z["rank"],r)
   self.assertEqual(F(z["squared_error"]),sum((x-y)**2 for x,y in zip(b,proj)))
   self.assertEqual(z["status"],"unique" if r==n else "nonunique")
 def test_zero(self):
  z=evaluate(dict(matrix=[["0","0"],["0","0"]],target=["2","3"]));self.assertEqual(z["projection"],["0","0"]);self.assertEqual(z["squared_error"],"13")
 def test_invalid(self):
  for a in ({},dict(matrix=[],target=[]),dict(matrix=[["1"],["1","2"]],target=["1","2"]),dict(matrix=[["1"]],target=[]),dict(matrix=[[False]],target=["1"]),dict(matrix=[["1/0"]],target=["1"]),dict(matrix=[["1000000000"]],target=["1"]),dict(matrix=[["0"]*9],target=["0"])):
   with self.assertRaises(ValueError):evaluate(a)
