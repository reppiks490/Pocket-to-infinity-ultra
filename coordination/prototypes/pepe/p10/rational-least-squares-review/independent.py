import random,json
from fractions import Fraction as F
from rational_least_squares import evaluate
def rref(A,n):
 A=[r[:] for r in A];p=[];i=0
 for j in range(n):
  k=next((k for k in range(i,len(A)) if A[k][j]),None)
  if k is None:continue
  A[i],A[k]=A[k],A[i];d=A[i][j];A[i]=[v/d for v in A[i]]
  for k in range(len(A)):
   if i!=k:
    d=A[k][j];A[k]=[x-d*y for x,y in zip(A[k],A[i])]
  p.append(j);i+=1
 return A,p
def mul(A,x):return [sum((v*w for v,w in zip(r,x)),F(0)) for r in A]
rng=random.Random(101597);counts={'zero':0,'unique':0,'nonunique':0}
for i in range(384):
 m,n=rng.randrange(1,9),rng.randrange(1,9)
 A=[[F(rng.randrange(-7,8),rng.randrange(1,7)) for _ in range(n)] for _ in range(m)]
 if i%7==0:A=[[F(0)]*n for _ in range(m)]
 elif i%3==0 and n>1:
  for r in A:r[-1]=r[0]*2
 b=[F(rng.randrange(-8,9),rng.randrange(1,7)) for _ in range(m)]
 _,p=rref(A,n);k=len(p);B=[[r[j] for j in p] for r in A];Bt=list(zip(*B))
 normal=[[sum(u*v for u,v in zip(c,d)) for d in Bt]+[sum(u*v for u,v in zip(c,b))] for c in Bt]
 G,q=rref(normal,k);assert len(q)==k
 x=[F(0)]*n
 for j,row in zip(p,G):x[j]=row[-1]
 fitted=mul(A,x);res=[u-v for u,v in zip(b,fitted)];err=sum(v*v for v in res)
 z=evaluate(dict(matrix=[list(map(str,r)) for r in A],target=list(map(str,b))))
 assert z['pivot_columns']==p and z['rank']==k and list(map(F,z['solution']))==x
 assert list(map(F,z['projection']))==fitted and list(map(F,z['residual']))==res and F(z['squared_error'])==err
 assert z['status']==('unique' if k==n else 'nonunique')
 assert not any(mul(list(zip(*A)),res))
 perturb=[v+F(rng.randrange(-2,3)) for v in x]
 assert sum((u-v)**2 for u,v in zip(b,mul(A,perturb)))>=err
 counts['zero' if k==0 else 'unique' if k==n else 'nonunique']+=1
print(json.dumps(dict(cases=384,counts=counts,seed=101597,reference='independent RREF normal equations')))
