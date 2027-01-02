"""Independent characteristic polynomial sign-count witness for formal symmetric matrices."""
from fractions import Fraction as F
import random,json
from symmetric_inertia import evaluate
def variations(s):
 q=[1 if x>0 else -1 for x in s if x];return sum(a!=b for a,b in zip(q,q[1:]))
def characteristic(M):
 n=len(M);B=[[F(i==j) for j in range(n)] for i in range(n)];coeff=[F(1)]
 for k in range(1,n+1):
  A=[[sum(M[i][t]*B[t][j] for t in range(n)) for j in range(n)] for i in range(n)]
  c=-sum(A[i][i] for i in range(n))/k;coeff.append(c)
  B=[[A[i][j]+(c if i==j else 0) for j in range(n)] for i in range(n)]
 assert all(not x for row in B for x in row)
 return coeff
def oracle(M):
 c=characteristic(M);z=0
 while len(c)>1 and not c[-1]:z+=1;c.pop()
 p=variations(c);q=variations([(-1)**i*x for i,x in enumerate(c)])
 assert p+q+z==len(M)
 return p,q,z
rng=random.Random(1589);total=0
for i in range(384):
 n=rng.randrange(1,9);M=[[F(0) for _ in range(n)] for _ in range(n)]
 for j in range(n):
  for k in range(j,n):M[j][k]=M[k][j]=F(rng.randrange(-4,5),rng.randrange(1,5))
 if i%4==0:
  for j in range(n):M[j][-1]=M[-1][j]=F(0)
 if i%4==1:
  for j in range(n):M[j][j]=F(0)
 x=evaluate(dict(matrix=[list(map(str,row)) for row in M]));p,q,z=oracle(M)
 assert (x["positive"],x["negative"],x["zero"],x["rank"])==(p,q,z,p+q)
 assert sorted(j for v in x["pivots"] for j in v["indices"])==list(range(n));total+=5
for a in ({},dict(matrix=[]),dict(matrix=[["1","0"]]),dict(matrix=[["0","1"],["0","0"]]),dict(matrix=[[False]]),dict(matrix=[["1/0"]]),dict(matrix=[["1000000000"]]),dict(matrix=[["0"]*9 for _ in range(9)])):
 try:evaluate(a)
 except ValueError:pass
 else:raise AssertionError("invalid accepted")
print(json.dumps(dict(cases=384,checks=total,refusals=8,scope="Exact characteristic polynomial; symmetric matrices have real eigenvalues.")))
