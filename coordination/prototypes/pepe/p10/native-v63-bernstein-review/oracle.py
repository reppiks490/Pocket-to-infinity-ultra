"""Independent algebraic verification for bounded formal Bernstein polynomials."""
from fractions import Fraction as F
from math import comb
from random import Random
import json
from bernstein import evaluate,load
r=Random(6309);checks=0;cases=0;tight=0
def reconstruct(b):
 n=len(b)-1;out=[F(0)]*(n+1)
 for i,v in enumerate(b):
  for j in range(n-i+1):out[i+j]+=v*comb(n,i)*comb(n-i,j)*(-1)**j
 return out
def compose(a,shift,scale,n):
 return [sum((a[j]*comb(j,i)*shift**(j-i)*scale**i for j in range(i,len(a))),F(0)) for i in range(n+1)]
work=[(["0"],0),(["1"],12),(["0","1","-1"],2),(["-1","3","-3","1"],3)]
for k in range(200):
 n=r.randrange(13);length=r.randrange(1,n+2)
 work.append(([f"{r.randrange(-10**12+1,10**12)}/{r.randrange(1,10**10)}" for _ in range(length)],n))
for p,n in work:
 qs=[str(F(i,63)) for i in range(64)];z=evaluate(dict(power=p,degree=n,queries=qs));a=list(map(F,p));a+= [F(0)]*(n+1-len(a));b,l,h=(list(map(F,z[k])) for k in ("bernstein","left","right"))
 assert reconstruct(b)==a and reconstruct(l)==compose(a,F(0),F(1,2),n) and reconstruct(h)==compose(a,F(1,2),F(1,2),n);checks+=3*(n+1)
 for key,vector in [("global_bounds",b),("left_bounds",l),("right_bounds",h),("subdivision_bounds",l+h)]:
  assert z[key]==[str(min(vector)),str(max(vector))];checks+=2
 assert min(b)<=min(l+h)<=max(l+h)<=max(b);checks+=2;tight+=min(b)<min(l+h) or max(l+h)<max(b)
 for i,q in enumerate(qs):
  t=F(q);v=F(0)
  for coefficient in reversed(a):v=v*t+coefficient
  half=l if t<=F(1,2) else h
  assert min(half)<=v<=max(half)
  assert z["queries"][i]==dict(index=i,t=str(t),value=str(v),half="left" if t<=F(1,2) else "right",half_bounds=[str(min(half)),str(max(half))]);checks+=6
 cases+=1
bad=[{},dict(power=["1"],degree=True,queries=["0"]),dict(power=["1"],degree=13,queries=["0"]),dict(power=["1","2"],degree=0,queries=["0"]),dict(power=["1"],degree=1,queries=["2"]),dict(power=["1/0"],degree=1,queries=["0"]),dict(power=["1"],degree=1,queries=["0"]*65),dict(power=[True],degree=1,queries=["0"])]
for x in bad:
 try:evaluate(x)
 except (ValueError,TypeError):pass
 else:raise AssertionError(x)
for s in ['{"power":[],"power":[]}', '{"degree":NaN}']:
 try:load(s)
 except ValueError:pass
 else:raise AssertionError(s)
print(json.dumps(dict(cases=cases,field_checks=checks,strictly_tighter_cases=tight,expected_refusals=len(bad)+2,scope="abstract rational polynomials only; midpoint convex hull not exact extrema"),sort_keys=True))
