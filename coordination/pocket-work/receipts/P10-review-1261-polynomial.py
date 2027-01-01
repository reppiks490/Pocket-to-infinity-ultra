"""Independent translated-coordinate polynomial oracle."""
from fractions import Fraction as F
from math import comb
import random,json
from polynomial_calculus import evaluate,load
rng=random.Random(1261);checks=pos=neg=0
def req(c,a,b):return dict(coefficients=list(map(str,c)),bounds=[str(a),str(b)])
def shifted(c,x):return [sum((v*comb(i,k)*x**(i-k) for i,v in enumerate(c) if i>=k),F(0)) for k in range(len(c))]
for i in range(240):
 n=rng.randint(1,32);c=[F(rng.randint(-30,30),rng.randint(1,19)) for _ in range(n)];a=F(rng.randint(-11,11),rng.randint(1,7));b=F(rng.randint(-11,11),rng.randint(1,7))
 z=evaluate(req(c,a,b));aa=shifted(c,a);bb=shifted(c,b);dx=b-a
 assert F(z["value_at_start"])==aa[0] and F(z["value_at_end"])==bb[0]
 assert F(z["derivative_at_start"])==(aa[1] if n>1 else F(0)) and F(z["derivative_at_end"])==(bb[1] if n>1 else F(0))
 integral=sum((val*dx**(k+1)/(k+1) for k,val in enumerate(aa)),F(0))
 assert F(z["signed_integral"])==integral
 dc=list(map(F,z["derivative"]));pc=list(map(F,z["primitive_zero_constant"]))
 assert dc==([F(k)*c[k] for k in range(1,n)] or [F(0)]) and pc[0]==0
 assert [pc[k+1]*(k+1) for k in range(n)]==c
 assert F(evaluate(req(c,b,a))["signed_integral"])==-integral
 assert F(evaluate(req(c,a,a))["signed_integral"])==0
 checks+=10+len(dc)+len(pc);pos+=3
for bad in [{},req([],0,1),req([1]*33,0,1),req(["1/0"],0,1),{"coefficients":[True],"bounds":["0","1"]},req([1],"x",1)]:
 try:evaluate(bad)
 except ValueError:neg+=1
 else:raise AssertionError("unexpected acceptance")
try:load('{"bounds":[],"bounds":[]}')
except ValueError:neg+=1
else:raise AssertionError("duplicate accepted")
print(json.dumps(dict(positive=pos,refusals=neg,field_checks=checks,scope="formal rational polynomial only")))
