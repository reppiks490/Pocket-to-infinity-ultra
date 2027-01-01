"""Independent v47 label intersection permutation benchmark: no physical or external claims."""
import sys,pathlib,subprocess,json,random
from fractions import Fraction as F
from collections import Counter
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_rounded_label_intersection"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),text=True,capture_output=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[dict(jsonrpc="2.0",id=1,method="initialize",params={"protocolVersion":"2025-11-25"}),dict(jsonrpc="2.0",id=2,method="tools/call",params={"name":name,"arguments":a})]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="47.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from decimal import Decimal,localcontext,ROUND_HALF_UP,ROUND_HALF_EVEN
def fmt(x,p,m):
 with localcontext() as ctx:
  ctx.prec=400
  d=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_EVEN if m=="half_even" else ROUND_HALF_UP)
  return format(abs(d) if not d else d,"f")
rng=random.Random(4717);pos=neg=checks=0;statuses={}
for j in range(12):
 original=F(j-6,2)
 a=[]
 for i in range(64):
  p=[0,2,8,32][(i+j)%4];m=["half_even","half_up"][i%2]
  z=original if j%3 else original+F(i%2,10)
  a.append(dict(id="r"+str(i),display=fmt(z,p,m),places=p,mode=m))
 results={}
 for mode in ("cli","stdio"):
  for items in [a,a[::-1]]:
   r=call(dict(reports=items),mode);pos+=1;s=r["intersection"];lo,hi=F(s["lower"]),F(s["upper"])
   expected=[]
   for row in items:
    x=F(row["display"]);h=F(1,2*10**row["places"]);m=row["mode"];p=row["places"]
    expected.append((x-h,x+h,fmt(x-h,p,m)==row["display"],fmt(x+h,p,m)==row["display"]))
   assert lo==max(z[0] for z in expected) and hi==min(z[1] for z in expected)
   lc=all(z[2] for z in expected if z[0]==lo);hc=all(z[3] for z in expected if z[1]==hi)
   assert s["lower_closed"]==lc and s["upper_closed"]==hc
   assert s["lower_binding_ids"]==[r["id"] for r,z in zip(items,expected) if z[0]==lo] and s["upper_binding_ids"]==[r["id"] for r,z in zip(items,expected) if z[1]==hi]
   status="empty" if lo>hi or lo==hi and not(lc and hc) else "point" if lo==hi else "interval";assert s["status"]==status
   for x in [lo,hi,(lo+hi)/2,lo-F(1,10**33),hi+F(1,10**33)]:
    matches=[fmt(x,t["places"],t["mode"])==t["display"] for t in items];checks+=len(matches)
    assert all(matches)==(status!="empty" and (lo<x<hi or x==lo and lc or x==hi and hc))
   key=tuple([s["status"],s["lower"],s["upper"],lc,hc,tuple(sorted(s["lower_binding_ids"])),tuple(sorted(s["upper_binding_ids"]))]);results[(mode,len(results))]=key
 assert len(set(results.values()))==1
 status=next(iter(results.values()))[0];statuses[status]=statuses.get(status,0)+1
 for mode in ("cli","stdio"):
  call(dict(reports=a+[a[0]]),mode,True);neg+=1
print(json.dumps(dict(workloads=12,reports_per_workload=64,positive=pos,refusals=neg,individual_label_checks=checks,statuses=statuses,local_only=True,external_host=False,scope="synthetic label intersection permutation invariance")))
