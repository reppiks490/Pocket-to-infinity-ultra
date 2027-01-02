"""Independent fresh-process abstract dispersion replication and reflection workload."""
import json,sys,subprocess,pathlib,random,hashlib
from itertools import product
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="math.abstract_absolute_dispersion"
from fractions import Fraction as F
R=random.Random(6603)
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="67.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])


def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"))
def args(P):return {"values":list(map(str,P))}
fields=["mean","median","mean_absolute_deviation_about_mean","mean_absolute_deviation_about_median","median_absolute_deviation","range"]
cases=[[F(R.randint(-500,500),R.randint(1,19)) for _ in range(n)] for n in [1,3,8,15,32,64]]
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 results=[]
 for P in cases:
  a=call(args(P),mode);b=call(args(P+list(reversed(P))),mode);c=call(args([3-2*x for x in P]),mode);positive+=3
  assert a["count"]==len(P) and b["count"]==2*len(P) and c["count"]==len(P);checks+=3
  for i,k in enumerate(fields):
   assert a[k]==b[k]
   assert F(c[k])==(3-2*F(a[k]) if i<2 else 2*F(a[k]));checks+=2
  for i,x in enumerate(P):
   assert F(a["rows"][i]["value"])==x and a["rows"][i]==b["rows"][i];checks+=2
   assert F(c["rows"][i]["absolute_from_mean"])==2*F(a["rows"][i]["absolute_from_mean"]);assert F(c["rows"][i]["absolute_from_median"])==2*F(a["rows"][i]["absolute_from_median"]);checks+=2
  results.append((a,b,c))
 for a in ({},{"values":[]},{"values":["0"]*129},{"values":["1/0"]},{"values":[True]},{"values":["1234567890123"]}):
  call(a,mode,True);negative+=1
 receipts.append(results)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_field_checks=checks,sha256=hashlib.sha256(enc(receipts[0]).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
