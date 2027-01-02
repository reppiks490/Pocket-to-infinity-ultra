import json,random
from fractions import Fraction as F
from sturm_count import evaluate
def multiply(a,b):
 out=[F(0)]*(len(a)+len(b)-1)
 for k in range(len(out)):out[k]=sum((a[i]*b[k-i] for i in range(len(a)) if 0<=k-i<len(b)),F(0))
 return out
def within_sqrt(d,lo,hi):return (lo<=0 or lo*lo<d) and hi>0 and hi*hi>d
r=random.Random(158110);checks=0;cases=0
for _ in range(320):
 roots=[F(r.randint(-4,4),r.randint(1,3)) for i in range(r.randrange(5))]
 ds=[r.choice([2,3,5,7]) for i in range(r.randrange((8-len(roots))//2+1))]
 p=[F(r.choice([-3,-1,1,3]))]
 for x in roots:p=multiply(p,[-x,F(1)])
 for d in ds:p=multiply(p,[-F(d),F(0),F(1)])
 coeff=list(map(str,p));lo=F(r.randint(-23,-10),5);mid=F(r.randint(-4,4),5);hi=F(r.randint(10,23),5)
 while lo in roots:lo-=F(1,11)
 while mid in roots:mid+=F(1,11)
 while hi in roots:hi+=F(1,11)
 def run(a,b):
  z=evaluate(dict(coefficients=coeff,lo=str(a),hi=str(b)))
  count=sum(a<x<b for x in set(roots))+sum(within_sqrt(d,a,b)+within_sqrt(d,-b,-a) for d in set(ds))
  assert z["distinct_real_roots"]==count and z["degree"]==len(p)-1
  assert z["lo_variations"]-z["hi_variations"]==count
  return count
 a,b,c=run(lo,mid),run(mid,hi),run(lo,hi);assert a+b==c;checks+=10;cases+=1
bad=[{},dict(coefficients=["0"],lo="-1",hi="1"),dict(coefficients=["1","0"],lo="-1",hi="1"),dict(coefficients=["0","1"],lo="0",hi="1"),dict(coefficients=["1"],lo="1",hi="1"),dict(coefficients=["1"]*10,lo="-1",hi="1"),dict(coefficients=[False],lo="-1",hi="1"),dict(coefficients=["1/0"],lo="-1",hi="1")]
for a in bad:
 try:evaluate(a)
 except ValueError:pass
 else:raise AssertionError("expected refusal")
print(json.dumps(dict(cases=cases,interval_queries=3*cases,field_checks=checks,expected_refusals=len(bad),source_tests=2)))
