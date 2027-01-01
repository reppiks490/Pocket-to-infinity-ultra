"""Independent sparse rounded-label compatibility on synthetic typed evidence."""
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_UP,ROUND_HALF_EVEN
from sparse_labels import evaluate
import json,random
def fmt(x,p,m):
 with localcontext() as c:
  c.prec=400
  v=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_UP if m=="half_up" else ROUND_HALF_EVEN)
  return format(abs(v) if not v else v,"f")
rng=random.Random(1044);cases=checks=refusals=0;outcomes={}
for j in range(384):
 n=[1,2,8,64][j%4];items=[];observed=[];states=[];v=F(rng.randrange(-1000,1000),20)
 for i in range(n):
  typ=(i+j)%7;p=[0,1,2,32][(i+j)%4];m=["half_even","half_up"][(i+j//5)%2];a={"id":str(i)}
  if j%11==0:typ=6
  if j%13==0:typ=0
  if typ==0:state="absent"
  elif typ==1:state="null";a["label"]=None
  elif typ==2:state="blank";a["label"]=" "
  elif typ==3:state="invalid";a["label"]=True
  elif typ==4:state="invalid";a["label"]={"display":"-0","places":0,"mode":"half_even"}
  else:
   state="observed";z=v if j%3 else v+F(i%3,10);display=fmt(z,p,m);a["label"]=dict(display=display,places=p,mode=m)
   x=F(display);h=F(1,2*10**p);observed.append((a["id"],x-h,x+h,fmt(x-h,p,m)==display,fmt(x+h,p,m)==display))
  items.append(a);states.append(state)
 r=evaluate(dict(items=items));s=r["observed_intersection"]
 assert r["states"]=={t:states.count(t) for t in ["absent","null","blank","invalid","observed"]} and r["observed"]==len(observed) and r["unavailable"]==n-len(observed)
 for item,row,state in zip(items,r["records"],states):
  assert row["state"]==state and row["raw_json"]==(json.dumps(item["label"],ensure_ascii=True,sort_keys=True,separators=(",",":")) if "label" in item else None)
  assert (row["preimage"] is not None)==(state=="observed");checks+=3
 if observed:
  lo=max(x[1] for x in observed);hi=min(x[2] for x in observed);lc=all(x[3] for x in observed if x[1]==lo);hc=all(x[4] for x in observed if x[2]==hi)
  st="empty" if lo>hi or lo==hi and not(lc and hc) else "point" if lo==hi else "interval"
  assert s==dict(status=st,lower=str(lo),upper=str(hi),lower_closed=lc,upper_closed=hc,lower_binding_ids=[x[0] for x in observed if x[1]==lo],upper_binding_ids=[x[0] for x in observed if x[2]==hi])
 else:st="unknown";assert s["status"]=="unknown" and s["lower"] is None and s["upper"] is None
 complete=len(observed)==n;expected=st if complete or st=="empty" else "unknown"
 assert r["complete"]==complete and r["complete_status"]==expected
 outcomes[expected]=outcomes.get(expected,0)+1;cases+=1
for o in [None,{},dict(items=[]),dict(items=[{"id":"a"}]*2),dict(items=[{"id":"X Y"}]),dict(items=[{"id":"a","other":0}]),dict(items=[{"id":str(i)} for i in range(65)])]:
 try:evaluate(o)
 except ValueError:refusals+=1
 else:raise AssertionError(o)
print(json.dumps(dict(cases=cases,record_field_checks=checks,outcomes=outcomes,refusals=refusals,scope="synthetic sparse same-original label compatibility; no actual value inference")))
