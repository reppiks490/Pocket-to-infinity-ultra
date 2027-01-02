import unittest,random
from fractions import Fraction as F
from symmetric_inertia import evaluate
class T(unittest.TestCase):
 def test_constructed_congruence(self):
  r=random.Random(5073)
  for i in range(256):
   n=r.randint(1,8);d=[F(r.choice([-3,-1,0,1,3])) for _ in range(n)]
   P=[[F(1) if j==k else F(r.randint(-3,3),r.randint(1,3)) if j>k else F(0) for j in range(n)] for k in range(n)]
   M=[[sum((P[k][i]*d[k]*P[k][j] for k in range(n)),F(0)) for j in range(n)] for i in range(n)]
   perm=list(range(n));r.shuffle(perm);M=[[M[i][j] for j in perm] for i in perm]
   z=evaluate(dict(matrix=[list(map(str,row)) for row in M]))
   self.assertEqual((z["positive"],z["negative"],z["zero"]),(sum(x>0 for x in d),sum(x<0 for x in d),sum(x==0 for x in d)));self.assertEqual(z["rank"],sum(x!=0 for x in d))
 def test_pair(self):
  z=evaluate(dict(matrix=[["0","2","0"],["2","0","1"],["0","1","0"]]))
  self.assertEqual((z["positive"],z["negative"],z["zero"]),(1,1,1));self.assertEqual(z["pivots"][0]["kind"],"offdiagonal_pair")
 def test_invalid(self):
  for a in ({},dict(matrix=[]),dict(matrix=[["1","0"]]),dict(matrix=[["0","1"],["0","0"]]),dict(matrix=[[False]]),dict(matrix=[["1/0"]]),dict(matrix=[["1000000000"]]),dict(matrix=[["0"]*9 for _ in range(9)])):
   with self.assertRaises(ValueError):evaluate(a)
if __name__=="__main__":unittest.main()
