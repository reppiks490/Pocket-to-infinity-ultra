import unittest,random
from fractions import Fraction as F
from characteristic_polynomial import evaluate
def det(A):
 if not A:return F(1)
 return sum(((-1)**j*A[0][j]*det([r[:j]+r[j+1:] for r in A[1:]]) for j in range(len(A))),F(0))
class T(unittest.TestCase):
 def test_reference(self):
  rng=random.Random(5177)
  for i in range(200):
   n=rng.randrange(1,6);A=[[F(rng.randrange(-4,5),rng.randrange(1,5)) for _ in range(n)] for _ in range(n)]
   z=evaluate(dict(matrix=[list(map(str,r)) for r in A]));c=list(map(F,z["coefficients_descending"]))
   self.assertEqual(len(c),n+1);self.assertEqual(c[0],1)
   for x in range(n+1):
    D=[[F(x)*(j==k)-A[j][k] for k in range(n)] for j in range(n)]
    self.assertEqual(sum(v*x**(n-k) for k,v in enumerate(c)),det(D))
   self.assertEqual(F(z["determinant"]),det(A))
 def test_reference_sparse6(self):
  z=evaluate(dict(matrix=[[str((i+1) if i==j else 0) for j in range(6)] for i in range(6)]))
  self.assertEqual(z["coefficients_descending"],["1","-21","175","-735","1624","-1764","720"])
 def test_refusals(self):
  for a in ({},dict(matrix=[]),dict(matrix=[["1","2"]]),dict(matrix=[["0"]*7]*7),dict(matrix=[[False]]),dict(matrix=[["1/0"]]),dict(matrix=[["1000000000"]]),dict(matrix=[["1"]],extra=0)):
   with self.assertRaises(ValueError):evaluate(a)
