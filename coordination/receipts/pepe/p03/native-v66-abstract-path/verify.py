"""Independent fresh-process abstract path, subdivision and shoelace workload."""
import json,sys,subprocess,pathlib,random,hashlib
from itertools import product
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="math.abstract_planar_path_signature"
from fractions import Fraction as F
R=random.Random(6603)
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="66.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"))
def args(P):return {"points":[list(map(str,p)) for p in P]}
def oracle(P):
 dx,dy=(P[-1][i]-P[0][i] for i in range(2))
 area=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(P,P[1:]+P[:1]))/2
 return [dx,dy],[[dx*dx/2,dx*dy/2+area],[dx*dy/2-area,dy*dy/2]],area
cases=[[[F(R.randint(-50,50),R.randint(1,7)),F(R.randint(-50,50),R.randint(1,7))] for _ in range(n)] for n in [2,3,6,15,22,32]]
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 results=[]
 for P in cases:
  L,S,A=oracle(P);z=call(args(P),mode);assert [F(v) for v in z["level1"]]==L and [[F(v) for v in row] for row in z["level2"]]==S and F(z["signed_area"])==A;checks+=7;positive+=1
  Q=[P[0]]
  for a,b in zip(P,P[1:]):Q.extend([[(a[i]+b[i])/2 for i in range(2)],b])
  w=call(args(Q),mode);assert w==z;checks+=8;positive+=1;results.append(z)
 for a in ({},{"points":[]},{"points":[["0","0"]]*65},{"points":[["0","1/0"],["0","0"]]},{"points":[[True,"0"],["0","0"]]},{"points":[["1234567890","0"],["0","0"]]}):
  call(a,mode,True);negative+=1
 receipts.append(results)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_field_checks=checks,sha256=hashlib.sha256(enc(receipts[0]).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
