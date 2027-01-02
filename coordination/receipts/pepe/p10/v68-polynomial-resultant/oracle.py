"""Independent Euclidean remainder resultant, formal rational coefficients."""
from fractions import Fraction as F
from random import Random
from polynomial_resultant import evaluate
import json
def remainder(a,b):
 a=a[:]
 while a and len(a)>=len(b):
  off=len(a)-len(b);f=a[-1]/b[-1]
  for i,v in enumerate(b):a[off+i]-=f*v
  while a and not a[-1]:a.pop()
 return a
def ref(a,b):
 m=len(a)-1;n=len(b)-1
 if not n:return b[0]**m
 if not m:return a[0]**n
 if m<n:return (-1)**(m*n)*ref(b,a)
 r=remainder(a,b)
 if not r:return F(0)
 return (-1)**(m*n)*b[-1]**(m-(len(r)-1))*ref(b,r)
rng=Random(6805)
def p(n):
 a=[F(rng.randint(-50,50),rng.randint(1,17)) for _ in range(n)]
 a[-1]=a[-1] or F(1);return a
cases=[([F(0),F(1)],[F(0),F(1)]),([F(2)],[F(3)]),([F(1),F(0),F(1)],[F(3),F(0),F(1)]),([F(1)]*9,[F(-1),F(0),F(1)])]
cases += [(p(rng.randint(1,9)),p(rng.randint(1,9))) for _ in range(300)]
checks=0
for a,b in cases:
 z=evaluate(dict(left=list(map(str,a)),right=list(map(str,b))))
 r=ref(a,b)
 assert F(z["resultant"])==r and z["common_root_over_algebraic_closure"]==(r==0) and z["left_degree"]==len(a)-1 and z["right_degree"]==len(b)-1;checks+=4
bad=[{},dict(left=["0"],right=["1"]),dict(left=["1","0"],right=["1"]),dict(left=["1"]*10,right=["1"]),dict(left=[False],right=["1"]),dict(left=["1/0"],right=["1"]),dict(left=["1.0"],right=["1"]),dict(left=["1"],right=["1000000000"])]
for a in bad:
 try:evaluate(a)
 except ValueError:pass
 else:raise AssertionError(a)
print(json.dumps(dict(cases=len(cases),field_checks=checks,expected_refusals=len(bad),scope="formal rational polynomials only"),sort_keys=True))
