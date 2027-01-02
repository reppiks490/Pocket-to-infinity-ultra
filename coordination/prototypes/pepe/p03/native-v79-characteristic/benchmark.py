"""Independent native v79 partition invariants."""
import json,sys,pathlib,subprocess,random,itertools,hashlib
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="math.abstract_rational_characteristic_polynomial"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert not r.returncode,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="79.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from fractions import Fraction as F
rng=random.Random(1614)
def args(A):return dict(matrix=[list(map(str,r)) for r in A])
cases=[]
for i in range(12):
 n=rng.randrange(1,7);A=[[F(rng.randrange(-4,5),rng.randrange(1,4)) for j in range(n)] for k in range(n)]
 if i%3==0:A[-1]=A[0][:] if n>1 else [F(0)]
 cases.append(A)
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 out=[]
 for A in cases:
  a=call(args(A),mode);b=call(args([[3*x for x in r] for r in A]),mode)
  c=list(map(F,a["coefficients_descending"]));d=list(map(F,b["coefficients_descending"]))
  assert d==[v*3**i for i,v in enumerate(c)];checks+=len(c)
  assert F(b["trace"])==3*F(a["trace"]);checks+=1
  assert F(b["determinant"])==3**len(A)*F(a["determinant"]);checks+=1
  assert a["cayley_hamilton_zero"] and b["cayley_hamilton_zero"];checks+=2
  positive+=2;out.extend([a,b])
 for a in ({},args([]),args([[F(1),F(2)]]),dict(matrix=[[True]]),dict(matrix=[["1/0"]]),args([[F(1)]*7]*7)):
  call(a,mode,True);negative+=1
 receipts.append(out)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_checks=checks,receipt_sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
