"""Fresh-process abstract Bernstein full bounded workloads; no physical interpretation."""
import json,sys,subprocess,pathlib,random,hashlib
from fractions import Fraction as F
from math import comb
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="math.abstract_bernstein_midpoint_enclosure"
rng=random.Random(6303)
q=[str(F(i,63)) for i in range(64)]
cases=[["0"]*13,["-3"],["0","1","-1"],["1/999999999999"]*13,[str((-1)**i*999999999999) for i in range(13)],[f"{rng.randrange(-10**12+1,10**12)}/{rng.randrange(1,10**10)}" for i in range(13)]]
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="63.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def fields(x):
 if isinstance(x,dict):return sum(fields(y) for y in x.values())
 if isinstance(x,list):return sum(fields(y) for y in x)
 return 1


def reconstruct(b):
 n=len(b)-1;out=[F(0)]*(n+1)
 for i,v in enumerate(b):
  for j in range(n-i+1):out[i+j]+=v*comb(n,i)*comb(n-i,j)*(-1)**j
 return out
def transform(a,shift,scale):
 return [sum((a[j]*comb(j,i)*shift**(j-i)*scale**i for j in range(i,len(a))),F(0)) for i in range(13)]
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 results=[]
 for power in cases:
  z=call({"power":power,"degree":12,"queries":q},mode);a=list(map(F,power));a+=[F(0)]*(13-len(a))
  b,l,h=[list(map(F,z[k])) for k in ("bernstein","left","right")]
  assert reconstruct(b)==a and reconstruct(l)==transform(a,F(0),F(1,2)) and reconstruct(h)==transform(a,F(1,2),F(1,2));checks+=39
  for field,vec in [("global_bounds",b),("left_bounds",l),("right_bounds",h),("subdivision_bounds",l+h)]:
   assert z[field]==[str(min(vec)),str(max(vec))];checks+=2
  for i,t in enumerate(q):
   t=F(t);v=F(0)
   for c in reversed(a):v=v*t+c
   half=l if t<=F(1,2) else h
   assert min(half)<=v<=max(half)
   assert z["queries"][i]==dict(index=i,t=str(t),value=str(v),half="left" if t<=F(1,2) else "right",half_bounds=[str(min(half)),str(max(half))]);checks+=6
  positive+=1;results.append(z)
 for a in ({"power":["1"],"degree":13,"queries":["0"]},{"power":["1"],"degree":True,"queries":["0"]},{"power":["1/0"],"degree":12,"queries":["0"]},{"power":["1"],"degree":12,"queries":["-1"]},{"power":["1"],"degree":12,"queries":["1"]*65},{"power":["1","2"],"degree":0,"queries":["0"]}):
  call(a,mode,True);negative+=1
 receipts.append(results)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_field_checks=checks,queries_per_case=64,sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":")).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
