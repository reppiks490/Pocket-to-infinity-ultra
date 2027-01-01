"""Independent v43 supplied sequence difference benchmark benchmark: no physical or external claims."""
import sys,pathlib,subprocess,json,random
from fractions import Fraction as F
from collections import Counter
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_forward_differences"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),text=True,capture_output=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[dict(jsonrpc="2.0",id=1,method="initialize",params={"protocolVersion":"2025-11-25"}),dict(jsonrpc="2.0",id=2,method="tools/call",params={"name":name,"arguments":a})]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="43.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from math import comb
rng=random.Random(43123);fields=pos=neg=cells=terms=0
for j in range(12):
 n=64;k=8
 values=[F(10**30+i*i) if j%3==0 else F(rng.randrange(-10**10,10**10),rng.randrange(1,10**8)) for i in range(n)]
 q=dict(values=list(map(str,values)),order=k);prev=None
 expected=[]
 for l in range(k+1):
  row=[sum((F((-1)**(l-i)*comb(l,i))*values[z+i] for i in range(l+1)),F(0)) for z in range(n-l)]
  expected.append(row);cells+=len(row);terms+=len(row)*(l+1)
 for mode in ("cli","stdio"):
  r=call(q,mode);pos+=1;assert r["declared"]==n and r["max_order"]==k
  for l,row in enumerate(expected):
   got=r["levels"][l];assert got["order"]==l and got["count"]==len(row) and got["constant"]==(len(set(row))==1)
   assert list(map(F,got["values"]))==row;fields+=len(row)+3
  assert r["total_cells"]==sum(map(len,expected));fields+=3
  if prev is not None:assert prev==r
  prev=r
for mode in ("cli","stdio"):
 for q in [dict(values=["0","1"],order=2),dict(values=["0","1/0"],order=1),dict(values=["0","1"],order=True),dict(values=["0"]*65,order=1),dict(values=["0","1"*41],order=1)]:call(q,mode,True);neg+=1
print(json.dumps(dict(workloads=12,input_values=768,level_cells=cells,independent_binomial_terms=terms,field_assertions=fields,positive=pos,refusals=neg,local_only=True,external_host=False,scope="synthetic abstract sequence arithmetic, no forecast")))
