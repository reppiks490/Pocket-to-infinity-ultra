"""Independent membership reference for exact abstract rounded-label preimage."""
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_UP,ROUND_HALF_EVEN
from preimage import evaluate
import json
cases=checks=refusals=0
def fmt(x,p,m):
 with localcontext() as c:
  c.prec=400
  v=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_UP if m=="half_up" else ROUND_HALF_EVEN)
  return format(abs(v) if not v else v,"f")
for p in [0,1,2,8,16,32]:
 for m in ["half_up","half_even"]:
  for n in list(range(-40,41))+[-10**80,10**80+1]:
   display=fmt(F(n,10**p),p,m)
   r=evaluate(dict(display=display,places=p,mode=m));cases+=1
   lo,hi=F(r["lower"]),F(r["upper"])
   assert hi-lo==F(1,10**p) and (hi+lo)/2==F(n,10**p)
   for t in range(-9,10):
    x=F(n,10**p)+F(t,8*10**p)
    inside=(lo<x<hi) or (lo==x and r["lower_closed"]) or (hi==x and r["upper_closed"])
    assert inside==(fmt(x,p,m)==display),(n,p,m,t,r)
    checks+=1
for v in [dict(display="-0",places=0,mode="half_even"),dict(display="01",places=0,mode="half_up"),dict(display="1.0",places=2,mode="half_up"),dict(display="1",places=True,mode="half_up"),dict(display="0",places=33,mode="half_up"),dict(display="0",places=0,mode="floor"),dict(display="1"*129,places=0,mode="half_even"),dict(display=["1"],places=0,mode="half_even"),dict(display="1",places=0,mode="half_even",extra=True),None]:
 try:evaluate(v)
 except ValueError:refusals+=1
 else:raise AssertionError(v)
print(json.dumps(dict(cases=cases,membership_checks=checks,refusals=refusals,scope="abstract exact decimal label compatibility only")))
