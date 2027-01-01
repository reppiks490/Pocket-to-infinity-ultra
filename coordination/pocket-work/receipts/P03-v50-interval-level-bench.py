"""Exact bounded interval sums and abstract level sets through fixed local transport."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name=None
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="50.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

import bisect
def row(a,b,c=True,d=True):return dict(lower=str(a),upper=str(b),lower_closed=c,upper_closed=d)
pos=neg=checks=0
for j in range(6):
 bounds=[(F((-1)**i*(10**20 if j==0 else j+1),1),F(((-1)**i*(10**20 if j==0 else j+1))*7+((i+j)%9),7),i%2==0,i%3==0) for i in range(64)]
 bounds=[(a,b,True if a==b else c,True if a==b else d) for a,b,c,d in bounds]
 lo=sum((a for a,b,c,d in bounds),F(0));hi=sum((b for a,b,c,d in bounds),F(0));lc=all(c for a,b,c,d in bounds);hc=all(d for a,b,c,d in bounds);t=[lo,hi,(lo+hi)/2,lo-1,hi+1,lo][j]
 a=dict(intervals=[row(*r) for r in bounds],target=str(t));name="math.abstract_interval_sum";prev=None
 for mode in ("cli","stdio"):
  z=call(a,mode);assert z["attainable_total"]==row(lo,hi,lc,hc);assert z["compatible"]==(lo<t<hi or t==lo and lc or t==hi and hc);assert z["count"]==64 and z["target"]==str(t);assert z["intervals"]==[row(*r) for r in bounds];checks+=5+64;pos+=1
  if prev is not None:assert z==prev
  prev=z
for j in range(6):
 xs=[F(10**20)+F(i,2) for i in range(64)];ys=[F(0 if i%7<3 else (-1)**(i+j)*(i%5+1),1) for i in range(64)];t=F(j%2)
 a=dict(points=[dict(x=str(x),y=str(y)) for x,y in zip(xs,ys)],target=str(t));name="math.abstract_piecewise_linear_level_set";prev=None
 def expected(x):
  i=bisect.bisect_left(xs,x)
  if i<len(xs) and xs[i]==x:return ys[i]==t
  if not 0<i<len(xs):return False
  l,r=xs[i-1],xs[i];return ys[i-1]*(r-x)+ys[i]*(x-l)==t*(r-l)
 for mode in ("cli","stdio"):
  z=call(a,mode);comp=[(F(q["lower"]),F(q["upper"])) for q in z["components"]];assert len(comp)==z["component_count"] and all(b<c for (_,b),(c,_) in zip(comp,comp[1:]));assert F(z["total_interval_width"])==sum((b-a for a,b in comp),F(0));probes=set(xs)
  for k in range(63):
   l,r=xs[k:k+2];ya,yb=ys[k:k+2];probes.update(l+(r-l)*F(i,7) for i in range(1,7))
   if ya!=yb:
    slope=(yb-ya)/(r-l);root=(t-(ya-slope*l))/slope
    if l<=root<=r:probes.add(root)
  for l,r in comp:probes.update([l,r,(l+r)/2])
  for x in probes:assert expected(x)==any(l<=x<=r for l,r in comp);checks+=1
  pos+=1
  if prev is not None:assert z==prev
  prev=z
for mode in ("cli","stdio"):
 name="math.abstract_interval_sum"
 for a in [dict(intervals=[],target="0"),dict(intervals=[row(1,1,False)],target="1"),dict(intervals=[row(0,1)]*65,target="0")]:call(a,mode,True);neg+=1
 name="math.abstract_piecewise_linear_level_set"
 for a in [dict(points=[],target="0"),dict(points=[dict(x="0",y="1")]*2,target="0"),dict(points=[dict(x="1",y=None)],target="0")]:call(a,mode,True);neg+=1
print(json.dumps(dict(workloads=12,positive=pos,refusals=neg,independent_field_membership_checks=checks,scope="synthetic scalar mathematics through local CLI and stdio")))
