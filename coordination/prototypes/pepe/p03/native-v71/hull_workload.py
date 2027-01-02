"""Independent native v70 abstract hull affine metamorphic workload."""
import json,sys,pathlib,subprocess,random,itertools,hashlib
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="math.abstract_rational_convex_hull"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert not r.returncode,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="71.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from fractions import Fraction as F
def args(pts):return {"points":[list(map(str,p)) for p in pts]}
rng=random.Random(713)
cases=[[(F(0),F(0))],[(F(i),F(i)*2) for i in range(5)],[(F(0),F(0)),(F(2),F(0)),(F(0),F(2))]]
cases.extend([(F(rng.randint(-5,5),rng.randint(1,3)),F(rng.randint(-5,5),rng.randint(1,3))) for _ in range(n)] for n in (6,12,24))
transforms=[(lambda p:p,F(1)),(lambda p:(2*p[0]+3,p[1]-5),F(2)),(lambda p:(-p[0],p[1]),F(1)),(lambda p:(p[0]+p[1],p[1]),F(1))]
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 out=[]
 for p in cases:
  orig=None
  for f,scale in transforms:
   q=[f(x) for x in p];z=call(args(q),mode);positive+=1
   h=[tuple(map(F,x)) for x in z["vertices"]];area=F(z["area"])
   assert h[0]==min(h) and len(h)==len(set(h)) and z["unique_points"]==len(set(q));checks+=3
   if orig is None:orig=(h,area,z["dimension"])
   else:
    assert set(h)=={f(x) for x in orig[0]};assert area==scale*orig[1];assert z["dimension"]==orig[2];checks+=3
   out.append(z)
 for a in ({},{"points":[]},{"points":[["0","0"]]*65},{"points":[["1/0","1"]]},{"points":[[False,"1"]]},{"points":[["1","2","3"]]}):
  call(a,mode,True);negative+=1
 receipts.append(out)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_checks=checks,sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
