"""Independent v38 exact grid count benchmark: no physical or external claims."""
import sys,pathlib,subprocess,json,random
from fractions import Fraction as F
from collections import Counter
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_decimal_grid_enclosure"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),text=True,capture_output=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[dict(jsonrpc="2.0",id=1,method="initialize",params={"protocolVersion":"2025-11-25"}),dict(jsonrpc="2.0",id=2,method="tools/call",params={"name":name,"arguments":a})]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="38.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from math import floor,ceil
cases=[]
for i in range(12):
 k=(i*7)%33;m=10**k
 t=10**(20+i)
 lo=F((-1 if i%2 else 1)*t,3*m);hi=lo+F(t+13,7*m)
 cases.append(dict(bounds=[str(lo),str(hi)],places=k))
cases[0]={"bounds":["1/3","1/3"],"places":0}
cases[1]={"bounds":["-9007199254740992","0"],"places":0}
pos=neg=fields=0;outputs=[]
for a in cases:
 lo,hi=map(F,a["bounds"]);m=10**a["places"]
 count=max(0,floor(hi*m)-ceil(lo*m)+1)
 outer=[F(floor(lo*m),m),F(ceil(hi*m),m)]
 inner=None if not count else [F(ceil(lo*m),m),F(floor(hi*m),m)]
 prev=None
 for mode in ("cli","stdio"):
  r=call(a,mode);pos+=1
  assert list(map(F,r["outer"]))==outer
  assert (None if r["inner"] is None else list(map(F,r["inner"])))==inner
  assert r["grid_points"]==dict(exact=str(count),safe_number=count if count<=2**53-1 else None)
  assert F(r["lower_expansion"])==lo-outer[0] and F(r["upper_expansion"])==outer[1]-hi and r["schema_version"]==2
  fields+=6
  if prev is not None:assert r==prev
  prev=r;outputs.append(r)
for mode in ("cli","stdio"):
 for x in [dict(bounds=["1","0"],places=0),dict(bounds=["0","1"],places=33),dict(bounds=["0","1/0"],places=0),dict(bounds=["0","1"],places=True)]:call(x,mode,True);neg+=1
script="const rows=JSON.parse(require('fs').readFileSync(0,'utf8'));for(const r of rows){const n=BigInt(r.grid_points.exact),v=r.grid_points.safe_number;if(n<=9007199254740991n){if(BigInt(v)!==n)process.exit(2)}else if(v!==null)process.exit(3)}console.log(rows.length)"
r=subprocess.run(["node","-e",script],input=json.dumps(outputs),text=True,capture_output=True,check=True)
assert int(r.stdout)==24
print(json.dumps(dict(workloads=12,field_assertions=fields,positive=pos,refusals=neg,node_roundtrips=24,local_only=True,external_host=False)))
