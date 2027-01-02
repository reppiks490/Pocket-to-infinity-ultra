"""Independent native v75 congruence invariance workload."""
import json,sys,pathlib,subprocess,random,itertools,hashlib
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="math.abstract_symmetric_rational_inertia"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert not r.returncode,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="75.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from fractions import Fraction as F
def args(M):return dict(matrix=[list(map(str,r)) for r in M])
rng=random.Random(1595);cases=[]
for i in range(12):
 n=1+i%8;d=[F(rng.choice((-3,-1,0,1,3)),rng.randrange(1,5)) for j in range(n)]
 P=[[F(1) if j==k else F(rng.randrange(-2,3)) if j>k else F(0) for j in range(n)] for k in range(n)]
 M=[[sum(P[k][a]*d[k]*P[k][b] for k in range(n)) for b in range(n)] for a in range(n)]
 count=(sum(x>0 for x in d),sum(x<0 for x in d),sum(x==0 for x in d))
 cases.append((M,count))
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 out=[]
 for M,(p,q,z) in cases:
  for A,w in [(M,(p,q,z)),([[-x for x in r] for r in M],(q,p,z))]:
   a=call(args(A),mode);assert (a["positive"],a["negative"],a["zero"])==w;assert a["dimension"]==len(M);assert a["rank"]==p+q;assert sorted(j for k in a["pivots"] for j in k["indices"])==list(range(len(M)));positive+=1;checks+=4
   out.append(a)
 for a in ({},args([]),args([[1,0]]),args([[0,1],[0,0]]),{"matrix":[[False]]},args([["1/0"]])):
  call(a,mode,True);negative+=1
 receipts.append(out)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_checks=checks,receipt_sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":")).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
