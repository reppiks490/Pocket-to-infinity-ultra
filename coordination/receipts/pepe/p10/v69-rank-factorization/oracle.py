"""Independent exact Gram-Schmidt pivot oracle and certificate checks."""
from fractions import Fraction as F
import random,json
from rank_factorization import evaluate
def dot(a,b):return sum((x*y for x,y in zip(a,b)),F(0))
def piv(A):
 ortho=[];p=[]
 for j,c in enumerate(zip(*A)):
  q=list(c)
  for u in ortho:
   f=dot(q,u)/dot(u,u);q=[x-f*y for x,y in zip(q,u)]
  if any(q):ortho.append(q);p.append(j)
 return p
rng=random.Random(6903)
cases=[[[F(0)]*8 for _ in range(8)],[[F(1),F(2),F(3)],[F(2),F(4),F(6)]],[[F(0),F(1)],[F(1),F(0)]]]
for _ in range(256):
 m,n=rng.randrange(1,9),rng.randrange(1,9)
 cases.append([[F(rng.randrange(-8,9),rng.randrange(1,9)) for j in range(n)] for i in range(m)])
checks=0
for A in cases:
 z=evaluate(dict(matrix=[list(map(str,row)) for row in A]));m,n=len(A),len(A[0]);p=piv(A);r=len(p)
 C,T,L=[[[F(x) for x in row] for row in z[k]] for k in ("column_basis","coordinates","left_inverse")]
 assert z["pivot_columns"]==p and z["rank"]==r and z["rows"]==m and z["columns"]==n;checks+=4
 assert C==[[row[j] for j in p] for row in A];checks+=m*r
 assert [[dot(C[i],[T[k][j] for k in range(r)]) for j in range(n)] for i in range(m)]==A;checks+=m*n
 assert [[dot(L[i],[C[k][j] for k in range(m)]) for j in range(r)] for i in range(r)]==[[F(i==j) for j in range(r)] for i in range(r)];checks+=r*r
bad=[{},dict(matrix=[]),dict(matrix=[[]]),dict(matrix=[["1"],["1","2"]]),dict(matrix=[[False]]),dict(matrix=[["1/0"]]),dict(matrix=[["1"]*9]),dict(matrix=[["1000000000"]])]
for a in bad:
 try:evaluate(a)
 except ValueError:pass
 else:raise AssertionError(a)
print(json.dumps(dict(cases=len(cases),field_checks=checks,expected_refusals=len(bad),scope="formal rational matrices only"),sort_keys=True))
