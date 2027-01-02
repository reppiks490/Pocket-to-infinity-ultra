"""Independent native v77 partition invariants."""
import json,sys,pathlib,subprocess,random,itertools,hashlib
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="math.abstract_rational_least_squares"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert not r.returncode,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="77.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from fractions import Fraction as F
rng=random.Random(1603)
def args(A,b):return dict(matrix=[list(map(str,r)) for r in A],target=list(map(str,b)))
cases=[]
for i in range(12):
 m=rng.randrange(2,8);n=rng.randrange(1,m+1)
 A=[[F(rng.randrange(-4,5),rng.randrange(1,4)) for j in range(n)] for k in range(m)]
 if i%3==0:
  for r in A:r[-1]=r[0] if n>1 else 0
 b=[F(rng.randrange(-5,6)) for j in range(m)]
 cases.append((A,b))
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 out=[]
 for A,b in cases:
  a=call(args(A,b),mode);c=call(args(A,[3*v for v in b]),mode)
  for key in ("solution","projection","residual"):
   assert list(map(F,c[key]))==[3*F(v) for v in a[key]];checks+=1
  assert F(c["squared_error"])==9*F(a["squared_error"]);checks+=1
  assert c["rank"]==a["rank"] and c["pivot_columns"]==a["pivot_columns"];checks+=2
  assert not any(map(F,a["normal_residual"])) and not any(map(F,c["normal_residual"]));checks+=2
  for z,target in ((a,b),(c,[3*v for v in b])):
   x=list(map(F,z["solution"]));fit=[sum(v*w for v,w in zip(row,x)) for row in A];res=[u-v for u,v in zip(target,fit)]
   assert fit==list(map(F,z["projection"])) and res==list(map(F,z["residual"]));checks+=2
  positive+=2;out.extend([a,c])
 for a in ({},args([],[]),args([[F(1)]],[]),dict(matrix=[[True]],target=["1"]),dict(matrix=[["1/0"]],target=["1"]),args([[F(1)]*9],[0])):
  call(a,mode,True);negative+=1
 receipts.append(out)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_checks=checks,receipt_sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
