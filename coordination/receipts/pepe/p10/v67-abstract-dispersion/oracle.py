"""Exact descriptive absolute dispersion independent common-scale integer oracle."""
from fractions import Fraction as F
from math import lcm
from random import Random
from dispersion import evaluate
import json
rng=Random(6701)
def center_rank(v):
 ordered=sorted(set(v));n=len(v)
 def rank(i):
  count=0
  for x in ordered:
   count+=v.count(x)
   if count>i:return x
 return F(rank((n-1)//2)+rank(n//2),2)
def check(vals):
 a=list(map(F,vals));n=len(a);D=lcm(*(x.denominator for x in a));z=[int(x*D) for x in a];total=sum(z)
 m=center_rank(z);delta=[abs(n*x-total) for x in z];dev=[abs(F(x)-m) for x in z]
 meddev=center_rank(dev)
 r=evaluate({"values":vals})
 expected={"count":n,"mean":str(F(total,n*D)),"median":str(m/D),"mean_absolute_deviation_about_mean":str(F(sum(delta),n*n*D)),"mean_absolute_deviation_about_median":str(sum(dev)/n/D),"median_absolute_deviation":str(meddev/D),"range":str(F(max(z)-min(z),D))}
 assert all(r[k]==v for k,v in expected.items())
 assert r["rows"]==[dict(index=i,value=str(a[i]),absolute_from_mean=str(F(delta[i],n*D)),absolute_from_median=str(dev[i]/D)) for i in range(n)]
 return 7+4*n
cases=[["0"],["1","2","3","4"],["999999999999.000000000001","999999999999.000000000002"],["0","0","0"],["1/"+str(x) for x in range(100000000001,100000000129)]]
for _ in range(192):
 cases.append([str(F(rng.randint(-999,999),rng.randint(1,127))) for _ in range(rng.randint(1,128))])
checks=sum(check(x) for x in cases)
bad=[{},{"values":[]},{"values":["0"]*129},{"values":[False]},{"values":["1/0"]},{"values":["1e1"]},{"values":["1234567890123"]},{"values":["0"],"extra":0}]
for a in bad:
 try:evaluate(a)
 except ValueError:pass
 else:raise AssertionError(a)
print(json.dumps(dict(cases=len(cases),field_checks=checks,expected_refusals=len(bad),scope="abstract supplied rational values only"),sort_keys=True))
