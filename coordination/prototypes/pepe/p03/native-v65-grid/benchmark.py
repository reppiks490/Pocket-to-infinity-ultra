"""Fresh-process bounded literal grid coordinate roundtrip workload."""
import json,sys,subprocess,pathlib,random,hashlib
from itertools import product
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="data.literal_grid_coordinates"
R=random.Random(6503)
pool=[None,False,True,0,1,-1,2**53-1,-(2**53-1),"0","é","e\u0301","雪","🧪","=1+1","\n",""]
cases=[(64,64,[[R.choice(pool) for _ in range(64)] for _ in range(64)]),(0,64,[]),(64,0,[[] for _ in range(64)]),(1,64,[[R.choice(pool) for _ in range(64)]]),(64,1,[[R.choice(pool)] for _ in range(64)]),(8,8,[[R.choice(pool) for _ in range(8)] for _ in range(8)])]
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="65.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def fields(x):
 if isinstance(x,dict):return sum(fields(y) for y in x.values())
 if isinstance(x,list):return sum(fields(y) for y in x)
 return 1




def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"))
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 results=[]
 for r,c,g in cases:
  z=call(dict(mode="long",rows=r,columns=c,grid=g),mode)
  w=[dict(row=i,column=j,value=g[i][j]) for i,j in product(range(r),range(c))]
  assert z["rows"]==r and z["columns"]==c and enc(z["cells"])==enc(w);checks+=2+3*len(w)
  inv=call(dict(mode="wide",rows=r,columns=c,cells=list(reversed(w))),mode)
  assert inv["rows"]==r and inv["columns"]==c and enc(inv["grid"])==enc(g);checks+=2+r*c
  positive+=2;results.append((z,inv))
 for a in (dict(mode="long",rows=1,columns=1,grid=[[1.0]]),dict(mode="long",rows=1,columns=1,grid=[[2**53]]),dict(mode="long",rows=1,columns=1,grid=[["x"*257]]),dict(mode="wide",rows=1,columns=1,cells=[]),dict(mode="wide",rows=1,columns=2,cells=[dict(row=0,column=0,value=0)]*2),dict(mode="long",rows=64,columns=64,grid=[["x"*128]*64 for _ in range(64)])):
  call(a,mode,True);negative+=1
 receipts.append(results)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_field_checks=checks,sha256=hashlib.sha256(enc(receipts[0]).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
