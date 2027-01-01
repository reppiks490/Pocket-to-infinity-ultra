"""Independent abstract scalar CDF large-input transport benchmark through fixed local transport."""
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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="51.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="math.abstract_cdf_distance"
checks=pos=neg=0
def rows(v):return {"items":[dict(point=str(x),a=str(a),b=str(b)) for x,a,b in v]}
def exact(v):
 v=sorted(v);ta=sum(a for x,a,b in v);tb=sum(b for x,a,b in v)
 if not ta or not tb:return None,None
 a=[(x,w/ta) for x,w,_ in v if w];b=[(x,w/tb) for x,_,w in v if w]
 i=j=0;left=a[0][1];right=b[0][1];cost=F(0)
 while i<len(a) and j<len(b):
  w=min(left,right);cost+=w*abs(a[i][0]-b[j][0]);left-=w;right-=w
  if left==0:
   i+=1
   if i<len(a):left=a[i][1]
  if right==0:
   j+=1
   if j<len(b):right=b[j][1]
 ks=max(abs(sum(w for q,w,_ in v if q<=x)/ta-sum(w for q,_,w in v if q<=x)/tb) for x,_,_ in v)
 return cost,ks
for k in range(6):
 v=[(F(10**20)+F(i,3),F((i*5+k)%11,7) if k!=5 else F(0),F((i*7+2*k)%13,11)) for i in range(64)]
 expected=exact(v);ta=sum(a for x,a,b in v);tb=sum(b for x,a,b in v)
 prev=None
 for mode in ("cli","stdio"):
  z=call(rows(v[::-1] if mode=="cli" else v),mode);assert z["count"]==64 and F(z["total_a"])==ta and F(z["total_b"])==tb
  assert (z["cdf_area"],z["max_cdf_difference"])==tuple(str(x) if x is not None else None for x in expected)
  assert len(z["rows"])==64
  for i,(x,a,b) in enumerate(v):
   q=z["rows"][i];assert (F(q["point"]),F(q["a"]),F(q["b"]))==(x,a,b)
   width=v[i+1][0]-x if i<63 else None
   assert q["next_width"]==(str(width) if width is not None else None)
   ca=sum(y for p,y,w in v if p<=x)/ta if ta and tb else None;cb=sum(w for p,y,w in v if p<=x)/tb if ta and tb else None
   assert q["cdf_a"]==(str(ca) if ca is not None else None) and q["cdf_b"]==(str(cb) if cb is not None else None)
   diff=ca-cb if ca is not None else None;area=abs(diff)*width if diff is not None and width is not None else None
   assert q["difference"]==(str(diff) if diff is not None else None) and q["area"]==(str(area) if area is not None else None)
   checks+=8
  checks+=6;pos+=1
  if prev is not None:assert prev==z
  prev=z
for mode in ("cli","stdio"):
 for a in (rows([]),rows([(0,-1,0)]),rows([("1",1,1),("1.0",1,1)]),rows([(i,1,1) for i in range(65)]),rows([(0,"1/0",1)]),{"items":[{"point":"0","a":"1","b":None}]}):
  call(a,mode,True);neg+=1
print(json.dumps(dict(workloads=6,positive=pos,refusals=neg,independent_field_checks=checks,scope="abstract scalar descriptive math only")))
