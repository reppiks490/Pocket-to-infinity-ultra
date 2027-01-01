"""Independent abstract rounded-label compatibility reference."""
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_UP,ROUND_HALF_EVEN
from compatibility import evaluate
import json,random
def fmt(x,p,m):
 with localcontext() as c:
  c.prec=400
  v=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_UP if m=="half_up" else ROUND_HALF_EVEN)
  return format(abs(v) if not v else v,"f")
def exact(label):
 p=label["places"];m=label["mode"];x=F(label["display"]);h=F(1,2*10**p)
 return (x-h,x+h,fmt(x-h,p,m)==label["display"],fmt(x+h,p,m)==label["display"])
rng=random.Random(1043);cases=checks=refusals=0;statuses={}
for j in range(512):
 n=[2,3,8,64][j%4];v=F(rng.randrange(-1000,1000),20)
 reports=[]
 for i in range(n):
  p=[0,1,2,8,32][(i+j)%5];m=["half_even","half_up"][(i+j//5)%2]
  z=v if j%3 else v+F(i%3,10)
  reports.append(dict(id=str(i),display=fmt(z,p,m),places=p,mode=m))
 if j%17==0:reports=[dict(id="a",display="0",places=0,mode="half_even"),dict(id="b",display="1",places=0,mode="half_up")]
 if j%19==0:reports=[dict(id="a",display="0",places=0,mode="half_up"),dict(id="b",display="1",places=0,mode="half_up")]
 r=evaluate(dict(reports=reports));rows=[exact(x) for x in reports];lo=max(x[0] for x in rows);hi=min(x[1] for x in rows)
 lc=all(x[2] for x in rows if x[0]==lo);hc=all(x[3] for x in rows if x[1]==hi)
 s=r["intersection"];status="empty" if lo>hi or lo==hi and not(lc and hc) else "point" if lo==hi else "interval"
 assert s==dict(status=status,lower=str(lo),upper=str(hi),lower_closed=lc,upper_closed=hc,lower_binding_ids=[a["id"] for a,x in zip(reports,rows) if x[0]==lo],upper_binding_ids=[a["id"] for a,x in zip(reports,rows) if x[1]==hi])
 assert r["declared"]==len(reports) and r["assumption"]=="same_abstract_original"
 for x in [lo,hi,(lo+hi)/2,lo-F(1,10**33),hi+F(1,10**33)]:
  expected=all(fmt(x,a["places"],a["mode"])==a["display"] for a in reports)
  inside=status!="empty" and (lo<x<hi or lo==x and lc or hi==x and hc)
  assert expected==inside;checks+=1
 cases+=1;statuses[status]=statuses.get(status,0)+1
for o in [None,{},dict(reports=[]),dict(reports=[reports[0]]*2),dict(reports=[dict(reports[0],id="X Y")]),dict(reports=[dict(reports[0],display="-0",places=0)]),dict(reports=[dict(reports[0],mode="floor")]),dict(reports=[dict(reports[0],places=True)]),dict(reports=[dict(reports[0],id=str(i)) for i in range(65)])]:
 try:evaluate(o)
 except ValueError:refusals+=1
 else:raise AssertionError(o)
print(json.dumps(dict(cases=cases,membership_checks=checks,statuses=statuses,refusals=refusals,scope="abstract same-original label compatibility only")))
