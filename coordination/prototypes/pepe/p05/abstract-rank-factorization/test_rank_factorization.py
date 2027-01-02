import unittest,random
from fractions import Fraction as F
from rank_factorization import evaluate
class T(unittest.TestCase):
 def test_constructed_rank(self):
  rng=random.Random(6905)
  for n in range(256):
   m,c=rng.randint(1,8),rng.randint(1,8);r=rng.randint(0,min(m,c))
   C=[[F(i==j) if i<r else F(rng.randint(-4,4),rng.randint(1,4)) for j in range(r)] for i in range(m)]
   D=[[F(i==j) if j<r else F(rng.randint(-4,4),rng.randint(1,4)) for j in range(c)] for i in range(r)]
   A=[[sum((C[i][k]*D[k][j] for k in range(r)),F(0)) for j in range(c)] for i in range(m)]
   rng.shuffle(A)
   perm=list(range(c));rng.shuffle(perm);A=[[row[i] for i in perm] for row in A]
   z=evaluate(dict(matrix=[list(map(str,row)) for row in A]))
   self.assertEqual(z["rank"],r)
   X,Y,L=[[[F(x) for x in row] for row in z[key]] for key in ("column_basis","coordinates","left_inverse")]
   self.assertEqual([[sum((X[i][k]*Y[k][j] for k in range(r)),F(0)) for j in range(c)] for i in range(m)],A)
   self.assertEqual([[sum((L[i][k]*X[k][j] for k in range(m)),F(0)) for j in range(r)] for i in range(r)],[[F(i==j) for j in range(r)] for i in range(r)])
 def test_refusals(self):
  for a in ({},dict(matrix=[]),dict(matrix=[[]]),dict(matrix=[["1"],["1","2"]]),dict(matrix=[[False]]),dict(matrix=[["1/0"]]),dict(matrix=[["1"]*9])):
   with self.assertRaises(ValueError):evaluate(a)
if __name__=="__main__":unittest.main()
