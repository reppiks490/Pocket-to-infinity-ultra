"""Independent v48 sparse compatibility benchmark: no physical or external claims."""
import sys,pathlib,subprocess,json,random
from fractions import Fraction as F
from collections import Counter
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_rounded_label_coverage"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),text=True,capture_output=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[dict(jsonrpc="2.0",id=1,method="initialize",params={"protocolVersion":"2025-11-25"}),dict(jsonrpc="2.0",id=2,method="tools/call",params={"name":name,"arguments":a})]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="48.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from decimal import Decimal,localcontext,ROUND_HALF_UP,ROUND_HALF_EVEN
def fmt(x,p,m):
 with localcontext() as ctx:
  ctx.prec=400
  d=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_EVEN if m=="half_even" else ROUND_HALF_UP)
  return format(abs(d) if not d else d,"f")
pos=neg=checks=0;statuses={}
for j in range(12):
 a=[];observed=[];states=[]
 for i in range(64):
  x=dict(id=str(i));t=(i+j)%8 if j!=0 else 0
  if t==0:s="absent"
  elif t==1:s="null";x["label"]=None
  elif t==2:s="blank";x["label"]="\t "
  elif t==3:s="invalid";x["label"]=False
  elif t==4:s="invalid";x["label"]={"display":"-0","places":0,"mode":"half_up"}
  else:
   s="observed";p=[0,2,32][i%3];m=["half_even","half_up"][i%2];v=F(j,2)+ (F(i%3,5) if j%2 else 0);label=fmt(v,p,m);x["label"]=dict(display=label,places=p,mode=m);q=F(label);h=F(1,2*10**p)
   observed.append((x["id"],q-h,q+h,fmt(q-h,p,m)==label,fmt(q+h,p,m)==label))
  a.append(x);states.append(s)
 prev=None
 for mode in ("cli","stdio"):
  r=call(dict(items=a),mode);pos+=1
  assert r["observed"]==len(observed) and r["unavailable"]==64-len(observed) and r["declared"]==64
  assert r["states"]=={s:states.count(s) for s in ("absent","null","blank","invalid","observed")}
  for x,y,s in zip(a,r["records"],states):
   assert y["id"]==x["id"] and y["state"]==s and y["raw_json"]==(json.dumps(x["label"],ensure_ascii=True,sort_keys=True,separators=(",",":")) if "label" in x else None) and (y["preimage"] is not None)==(s=="observed");checks+=4
  if observed:
   lo=max(x[1] for x in observed);hi=min(x[2] for x in observed);lc=all(x[3] for x in observed if x[1]==lo);hc=all(x[4] for x in observed if x[2]==hi)
   status="empty" if lo>hi or lo==hi and not(lc and hc) else "point" if lo==hi else "interval"
   assert r["observed_intersection"]==dict(status=status,lower=str(lo),upper=str(hi),lower_closed=lc,upper_closed=hc,lower_binding_ids=[x[0] for x in observed if x[1]==lo],upper_binding_ids=[x[0] for x in observed if x[2]==hi])
  else:status="unknown";assert r["observed_intersection"]["status"]=="unknown"
  assert not r["complete"] and r["complete_status"]==("empty" if status=="empty" else "unknown")
  if prev is not None:assert prev==r
  prev=r
 statuses[prev["complete_status"]]=statuses.get(prev["complete_status"],0)+1
for mode in ("cli","stdio"):
 for bad in [dict(items=a+[a[0]]),dict(items=[dict(id="a",label={"display":["0"],"mode":"half_even","places":0})]),dict(items=[dict(id="a",label="x"*129)]),dict(items=[dict(id="a",label=9007199254740992)]),dict(items=[dict(id="a",label={"display":"0","places":0,"mode":"half_even","other":1})])]:call(bad,mode,True);neg+=1
print(json.dumps(dict(workloads=12,records_per_workload=64,positive=pos,refusals=neg,record_field_checks=checks,statuses=statuses,local_only=True,external_host=False,scope="synthetic sparse label omission and contradictory evidence")))
