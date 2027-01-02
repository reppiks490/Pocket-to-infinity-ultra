"""Independent native v70 Sturm root count interval workload."""
import json,sys,pathlib,subprocess,random,itertools,hashlib
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="math.abstract_rational_sturm_count"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert not r.returncode,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="73.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from fractions import Fraction as F
def args(c,l,h):return dict(coefficients=list(map(str,c)),lo=str(l),hi=str(h))
# Known factor roots, including multiplicity and two irrational roots (x^2-2).
cases=[([1],-3,0,3,0,0),([0,0,1],-3,-1,3,0,1),([-2,0,1],-3,0,3,1,1),([2,-3,0,1],-3,0,3,1,1),([1,0,1],-3,0,3,0,0),([-6,1,1],-4,0,4,1,1)]
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 out=[]
 for c,l,m,h,x,y in cases:
  for a,b,count,poly in [(l,m,x,c),(m,h,y,c),(l,h,x+y,c),(l,h,x+y,[-2*k for k in c])]:
   z=call(args(poly,a,b),mode);positive+=1
   assert z["distinct_real_roots"]==count;assert z["lo_variations"]-z["hi_variations"]==count;assert z["degree"]==len(c)-1;checks+=3
   out.append(z)
 for a in ({},args([0],-1,1),args([0,1],0,1),args([1],1,1),args([1,0],-1,1),args([1]*10,-1,1)):
  call(a,mode,True);negative+=1
 receipts.append(out)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_checks=checks,sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
