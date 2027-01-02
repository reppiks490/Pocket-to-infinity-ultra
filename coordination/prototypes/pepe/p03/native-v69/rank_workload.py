"""Independent fresh-process rank certificate metamorphic workload."""
import json,sys,subprocess,pathlib,random,hashlib
from itertools import product
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="math.abstract_rational_rank_factorization"
from fractions import Fraction as F
R=random.Random(6603)
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="69.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])



def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"))
def args(A):return {"matrix":[list(map(str,row)) for row in A]}
def make(m,n,r):
 C=[[F(i==k) if i<r else F(R.randint(-3,3),R.randint(1,3)) for k in range(r)] for i in range(m)]
 T=[[F(j==k) if j<r else F(R.randint(-3,3),R.randint(1,3)) for j in range(n)] for k in range(r)]
 return [[sum((C[i][k]*T[k][j] for k in range(r)),F(0)) for j in range(n)] for i in range(m)]
def variants(A):
 B=[row[:] for row in A];B[0]=[x+2*y for x,y in zip(B[0],B[1])]
 C=[list(reversed(row)) for row in A]
 D=list(map(list,zip(*A)))
 return [A,B,C,D]
cases=[(make(m,n,r),r) for m,n,r in [(2,2,0),(3,5,1),(5,3,2),(3,3,3),(6,7,4),(8,8,8)]]
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 results=[]
 for A,r in cases:
  for B in variants(A):
   z=call(args(B),mode);positive+=1;m,n=len(B),len(B[0])
   C,T,L=[[[F(x) for x in row] for row in z[k]] for k in ("column_basis","coordinates","left_inverse")]
   assert z["rank"]==r and z["rows"]==m and z["columns"]==n
   assert [[sum(C[i][k]*T[k][j] for k in range(r)) for j in range(n)] for i in range(m)]==B
   assert [[sum(L[i][k]*C[k][j] for k in range(m)) for j in range(r)] for i in range(r)]==[[F(i==j) for j in range(r)] for i in range(r)]
   assert [[T[i][j] for j in z["pivot_columns"]] for i in range(r)]==[[F(i==j) for j in range(r)] for i in range(r)];checks+=6
   results.append(z)
 for a in ({},{"matrix":[]},{"matrix":[[]]},{"matrix":[["1"],["1","2"]]},{"matrix":[[False]]},{"matrix":[["1/0"]]}):
  call(a,mode,True);negative+=1
 receipts.append(results)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_field_checks=checks,sha256=hashlib.sha256(enc(receipts[0]).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
