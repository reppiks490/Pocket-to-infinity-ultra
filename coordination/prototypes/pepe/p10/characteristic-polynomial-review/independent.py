from fractions import Fraction as F
from itertools import combinations
import random,json
from characteristic_polynomial import evaluate
def det(A):
 A=[r[:] for r in A];n=len(A);d=F(1)
 for j in range(n):
  k=next((k for k in range(j,n) if A[k][j]),None)
  if k is None:return F(0)
  if k!=j:A[k],A[j]=A[j],A[k];d=-d
  v=A[j][j];d*=v
  for k in range(j+1,n):
   q=A[k][j]/v
   A[k]=[x-q*y for x,y in zip(A[k],A[j])]
 return d
rng=random.Random(10505);minors=0;singular=0
for i in range(384):
 n=rng.randrange(1,7);A=[[F(rng.randrange(-8,9),rng.randrange(1,7)) for _ in range(n)] for _ in range(n)]
 if i%4==0:A[-1]=A[0][:] if n>1 else [F(0)]
 expected=[F(1)]
 for k in range(1,n+1):
  pairs=list(combinations(range(n),k));minors+=len(pairs)
  expected.append((-1)**k*sum(det([[A[x][y] for y in z] for x in z]) for z in pairs))
 z=evaluate(dict(matrix=[list(map(str,r)) for r in A]));assert list(map(F,z["coefficients_descending"]))==expected
 assert F(z["trace"])==sum(A[j][j] for j in range(n)) and F(z["determinant"])==det(A)
 assert z["cayley_hamilton_zero"];singular+=not det(A)
 # Similarity by reversing rows and columns simultaneously preserves polynomial.
 B=[list(reversed(r)) for r in reversed(A)]
 assert evaluate(dict(matrix=[list(map(str,r)) for r in B]))["coefficients_descending"]==z["coefficients_descending"]
print(json.dumps(dict(cases=384,principal_minors=minors,singular=singular,seed=10505,reference="exact principal minor coefficients, Gaussian determinant")))
