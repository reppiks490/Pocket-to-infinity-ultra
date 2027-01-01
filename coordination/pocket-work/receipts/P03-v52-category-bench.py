"""Independent abstract category partition maximum-input transport benchmark through fixed local transport."""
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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="52.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="math.abstract_category_partition"
def request(a,b,l,h):
 def conv(v):return [dict(start=str(x),end=str(y),label=k) for x,y,k in v]
 return {"domain":[str(l),str(h)],"left":conv(a),"right":conv(b)}
pos=neg=checks=0
for j in range(6):
 l=F(10**11) if j==0 else F(-16);u=F(1,10**12) if j==0 else F(1,4);h=l+130*u
 a=[(l+(4*i+1)*u,l+(4*i+2+(j%2))*u,"abc"[(i+j)%3]) for i in range(32)]
 b=[(l+(4*i+2)*u,l+(4*i+4)*u,"abc"[(i+2*j)%3]) for i in range(32)]
 if j==4:a=[]
 if j==5:b=[]
 def length(v):return sum((y-x for x,y,_ in v),F(0))
 match=diff=F(0)
 for x,y,k in a:
  for z,w,t in b:
   v=max(F(0),min(y,w)-max(x,z))
   if k==t:match+=v
   else:diff+=v
 joint=match+diff;la=length(a)-joint;lb=length(b)-joint;unknown=h-l-match-diff-la-lb
 # decimal exact literals at the extreme offset fit the reviewed decimal bounds
 req=request(a,b,l,h)
 if j==0:
  from decimal import Decimal,localcontext
  def literal(v):
   with localcontext() as c:
    c.prec=60
    return format(Decimal(v.numerator)/Decimal(v.denominator),"f")
  req={"domain":[literal(l),literal(h)],"left":[dict(start=literal(x),end=literal(y),label=k) for x,y,k in a],"right":[dict(start=literal(x),end=literal(y),label=k) for x,y,k in b]}
 prev=None
 for mode in ("cli","stdio"):
  z=call(req,mode);exp=[match,diff,la,lb,unknown];assert [F(x["length"]) for x in z["categories"]]==exp
  assert F(z["joint_known_length"])==joint and z["match_fraction_given_joint"]==(str(match/joint) if joint else None)
  assert F(z["domain_length"])==h-l
  rr=z["segments"];assert F(rr[0]["start"])==l and F(rr[-1]["end"])==h and all(x["end"]==y["start"] for x,y in zip(rr,rr[1:]))
  for s in rr:
   q=(F(s["start"])+F(s["end"]))/2
   left=[k for x,y,k in a if x<=q<y];right=[k for x,y,k in b if x<=q<y]
   assert s["left"]==(left[0] if left else None) and s["right"]==(right[0] if right else None)
   assert F(s["length"])==F(s["end"])-F(s["start"]);checks+=3
  checks+=11;pos+=1
  if prev is not None:assert prev==z
  prev=z
for mode in ("cli","stdio"):
 for a in [request([(0,2,"a"),(1,3,"b")],[],0,6),request([(0,7,"a")],[],0,6),request([(0,0,"a")],[],0,6),request([(i,i+1,"a") for i in range(33)],[],0,40),request([],[],1,0),request([(0,1,"")],[],0,6)]:
  call(a,mode,True);neg+=1
print(json.dumps(dict(workloads=6,positive=pos,refusals=neg,independent_field_checks=checks,scope="abstract half-open category intervals only")))
