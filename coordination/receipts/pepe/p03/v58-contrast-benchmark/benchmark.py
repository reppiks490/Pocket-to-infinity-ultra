"""Independent abstract signed linear contrast maximum-input transport benchmark through fixed local transport."""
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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="58.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="math.abstract_signed_linear_contrasts"
import random
rng=random.Random(5803);pos=neg=checks=0
for j in range(6):
 n=32 if j!=5 else 1;m=16 if j!=5 else 1
 ids=["r%d"%i for i in range(n)]
 values=[F(rng.randrange(-9,10),rng.randrange(1,8)) for i in ids]
 if j==2: values=[F(0)]*n
 if j==3: values=[F(999999999900+i) for i in range(n)]
 if j==4: values=[F(-7,3)]*n
 weights=[]
 for k in range(m):
  w=[F(rng.randrange(-9,10),rng.randrange(1,8)) for _ in ids]
  if k%3==0: w[-1]=-sum(w[:-1],F(0))
  if k%3==1 and j==1:w=[F(0)]*n
  weights.append(w)
 a={"rows":[{"id":i,"value":str(v)} for i,v in zip(ids,values)],"contrasts":[{"id":"c%d"%k,"weights":dict(zip(ids,map(str,w)))} for k,w in enumerate(weights)]}
 prev=None
 for mode in ("cli","stdio"):
  z=call(a,mode);assert len(z["rows"])==n and len(z["contrasts"])==m
  for i,r in enumerate(z["rows"]):assert r=={"id":ids[i],"value":str(values[i])};checks+=2
  for k,(w,r) in enumerate(zip(weights,z["contrasts"])):
   p=[v*q for v,q in zip(values,w)];total=sum(p,F(0));mass=sum(map(abs,p),F(0));ws=sum(w,F(0))
   assert r["id"]=="c%d"%k and list(map(F,r["weights"]))==w and list(map(F,r["contributions"]))==p
   assert F(r["total"])==total and F(r["absolute"])==mass and F(r["positive"])==(mass+total)/2 and F(r["negative"])==(total-mass)/2
   assert F(r["weight_sum"])==ws and r["offset_invariant"]==(ws==0)
   assert (None if not mass else F(1)-abs(total)/mass)==(None if r["cancellation_fraction"] is None else F(r["cancellation_fraction"]))
   assert sum((v+13)*q for v,q in zip(values,w))-total==13*ws
   checks+=11+2*n
  if prev is not None:assert prev==z
  prev=z;pos+=1
for mode in ("cli","stdio"):
 row={"id":"r0","value":"1"};c={"id":"c0","weights":{"r0":"1"}}
 for a in [{"rows":[],"contrasts":[c]},{"rows":[row]*33,"contrasts":[c]},{"rows":[row],"contrasts":[]},{"rows":[row],"contrasts":[{"id":"c0","weights":{}}]},{"rows":[{"id":"r0","value":"1/0"}],"contrasts":[c]},{"rows":[row],"contrasts":[{"id":"c0","weights":{"r0":"1","extra":"2"}}]}]:
  call(a,mode,True);neg+=1
print(json.dumps(dict(version="58.0.0",positive=pos,refusals=neg,independent_field_checks=checks,scope="supplied abstract signed values only",oracle="absolute mass decomposition and common-offset identity"),sort_keys=True))
