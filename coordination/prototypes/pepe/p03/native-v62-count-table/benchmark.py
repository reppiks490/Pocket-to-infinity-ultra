"""Independent v62 abstract count-table reference over full-size tables."""
import json,sys,subprocess,pathlib,random,hashlib
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="math.abstract_count_table_reference"
rng=random.Random(6203)
cases=[[[0]*16 for _ in range(16)],[[999999999999]*16 for _ in range(16)],[[int(i==j) for j in range(16)] for i in range(16)],[[i*j for j in range(16)] for i in range(16)],[[rng.randrange(10**12) for j in range(16)] for i in range(16)],[[0 if i==0 or j==15 else rng.randrange(1,10**12) for j in range(16)] for i in range(16)]]
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="62.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def fields(x):
 if isinstance(x,dict):return sum(fields(y) for y in x.values())
 if isinstance(x,list):return sum(fields(y) for y in x)
 return 1

positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 results=[]
 for a in cases:
  z=call({"counts":a},mode)
  n,k=len(a),len(a[0]);rs=[sum(row) for row in a];cs=[sum(col) for col in zip(*a)];total=sum(rs)
  assert z["rows"]==n and z["columns"]==k and z["total"]==total and z["row_totals"]==rs and z["column_totals"]==cs;checks+=5
  metric=sum((F(total*a[i][j]**2,rs[i]*cs[j]) for i in range(n) for j in range(k) if rs[i]*cs[j]),F(0))-total if total else None
  zeros=sum(not(rs[i]*cs[j]) for i in range(n) for j in range(k)) if total else None
  assert z["descriptive_chi_square"]==(str(metric) if total else None) and z["zero_expected_cells"]==zeros;checks+=2
  for i in range(n):
   for j in range(k):
    v=a[i][j];p=rs[i]*cs[j];q=total*v-p
    rec=dict(row=i,column=j,count=v,expected=str(F(p,total)) if total else None,residual=str(F(q,total)) if total else None,contribution=str(F(q*q,total*p)) if total and p else None)
    assert rec==z["cells"][i*k+j],(i,j);checks+=len(rec)
  assert len(z["cells"])==n*k;checks+=1
  positive+=1;results.append(z)
 for a in ([[1]],[[1,2],[3]],[[0,-1],[1,1]],[[True,0],[0,1]],[[10**12,0],[0,1]],[[0]*16 for _ in range(17)]):
  call({"counts":a},mode,True);negative+=1
 receipts.append(results)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_field_checks=checks,cells_per_case=256,sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":")).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
