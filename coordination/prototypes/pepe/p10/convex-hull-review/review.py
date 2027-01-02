import random,json
from fractions import Fraction as F
from convex_hull import evaluate
def area3(a,b,c):
 return (a[0]*(b[1]-c[1])+b[0]*(c[1]-a[1])+c[0]*(a[1]-b[1]))
def reference(points):
 p=sorted(set(points))
 if len(p)==1:return p,F(0)
 first=p[0];cur=first;h=[]
 for _ in range(len(p)+1):
  h.append(cur);cand=next(x for x in p if x!=cur)
  for x in p:
   d=area3(cur,cand,x);dist=lambda y:sum((a-b)**2 for a,b in zip(y,cur))
   if d<0 or (d==0 and dist(x)>dist(cand)):cand=x
  cur=cand
  if cur==first:break
 else:raise AssertionError("reference loop")
 return h,sum((area3(h[0],h[i],h[i+1]) for i in range(1,len(h)-1)),F(0))/2
r=random.Random(157310);cases=[]
for i in range(300):
 a=[(F(r.randint(-20,20),r.randint(1,7)),F(r.randint(-20,20),r.randint(1,7))) for _ in range(r.randint(1,24))]
 if i%7==0:a=[(x,F(3,7)*x+F(2,3)) for x,y in a]
 cases.append(a)
cases.extend([[(F(i),F(i*i)) for i in range(-32,32)],[(F(1,999999937),F(1,999999929))]*64,[(F(-999999999),F(0)),(F(999999999),F(0)),(F(0),F(1,999999937))]])
checks=0
for p in cases:
 h,a=reference(p)
 z=evaluate(dict(points=[list(map(str,x)) for x in p]))
 assert z["vertices"]==[list(map(str,x)) for x in h]
 assert F(z["area"])==a
 assert z["input_points"]==len(p)
 assert z["unique_points"]==len(set(p))
 assert z["dimension"]==(2 if a else 1 if len(h)>1 else 0)
 checks+=5
bad=[{},dict(points=[]),dict(points=[["0","0"]]*65),dict(points=[["1/0","2"]]),dict(points=[["1","2","3"]]),dict(points=[[False,"1"]]),dict(points=[["1e3","2"]]),dict(points=[["1000000000","1"]])]
for a in bad:
 try:evaluate(a)
 except ValueError:pass
 else:raise AssertionError("expected refusal")
print(json.dumps(dict(cases=len(cases),field_checks=checks,expected_refusals=len(bad),source_tests=2,local_only=True)))
