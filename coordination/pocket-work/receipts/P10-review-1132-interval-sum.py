"""Independent bounded exact interval sum oracle."""
import json,itertools,random
from fractions import Fraction as F
from interval_sum import evaluate
def row(a,b,c=True,d=True):return dict(lower=str(a),upper=str(b),lower_closed=c,upper_closed=d)
rng=random.Random(1132);cases=checks=ref=0
for size in range(1,9):
 for k in range(24):
  bounds=[]
  for i in range(size):
   a=F(rng.randrange(-80,81),rng.randrange(1,11));b=a+F(rng.randrange(0,40),rng.randrange(1,11));c,d=(True,True) if a==b else (bool(rng.randrange(2)),bool(rng.randrange(2)));bounds.append((a,b,c,d))
  vertices=list(itertools.product(*[[(a,c),(b,d)] if a!=b else [(a,True)] for a,b,c,d in bounds]))
  vals=[(sum((v[0] for v in z),F(0)),all(v[1] for v in z)) for z in vertices]
  lo=min(x[0] for x in vals);hi=max(x[0] for x in vals);lc=any(x[1] for x in vals if x[0]==lo);hc=any(x[1] for x in vals if x[0]==hi)
  for t in (lo-F(1,11),lo,(lo+hi)/2,hi,hi+F(1,11)):
   z=evaluate(dict(intervals=[row(*a) for a in bounds],target=str(t)));assert z['attainable_total']==row(lo,hi,lc,hc)
   assert z['compatible']==(lo<t<hi or t==lo and lc or t==hi and hc);assert z['count']==size and z['target']==str(t);checks+=4
  cases+=5
a=10**55;z=evaluate(dict(intervals=[row(a,a+1)]*32+[row(-a,-a+1)]*32,target="32"));assert z['attainable_total']==row(0,64) and z['compatible'];cases+=1;checks+=2
for bad in [dict(intervals=[],target="0"),dict(intervals=[row(1,0)],target="0"),dict(intervals=[row(1,1,False)],target="1"),dict(intervals=[row("1/0","2")],target="1"),dict(intervals=[row("0","1",1,True)],target="0"),dict(intervals=[row(0,1)]*65,target="1"),dict(intervals=[row(0,1)],target="x"),dict(intervals=[row(0,1)],target="0",extra=True)]:
 try:evaluate(bad)
 except ValueError:ref+=1
 else:raise AssertionError(bad)
print(json.dumps(dict(positive=cases,field_checks=checks,refusals=ref,reference="independent vertex enumeration up to eight intervals and 64-input cancellation")))
