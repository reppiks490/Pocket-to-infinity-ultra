"""Independent v39 exact rational bin membership benchmark: no physical or external claims."""
import sys,pathlib,subprocess,json,random
from fractions import Fraction as F
from collections import Counter
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_rational_binning"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),text=True,capture_output=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[dict(jsonrpc="2.0",id=1,method="initialize",params={"protocolVersion":"2025-11-25"}),dict(jsonrpc="2.0",id=2,method="tools/call",params={"name":name,"arguments":a})]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="39.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
rng=random.Random(39123);fields=pos=neg=checks=0
for j in range(12):
 d=10**25+3+j;off=10**20 if j%2 else 0;steps=[0]
 for _ in range(64):steps.append(steps[-1]+rng.randrange(1,20))
 edges=[F(off*d+x,d) for x in steps]
 v=[edges[0]-F(1,d),edges[-1]+F(1,d),edges[-1],edges[0]]+[F(off*d+rng.randrange(0,steps[-1]+1),d) for _ in range(60)]
 expected=[]
 for x in v:
  if x<edges[0]:expected.append("below")
  elif x>edges[-1]:expected.append("above")
  else:
   hits=[i for i,(a,b) in enumerate(zip(edges,edges[1:])) if a<=x<b or (i==63 and x==b)]
   assert len(hits)==1;expected.append(hits[0]);checks+=64
 counts=[expected.count(x) for x in range(64)]
 a=dict(edges=list(map(str,edges)),values=list(map(str,v)));prev=None
 for mode in ("cli","stdio"):
  r=call(a,mode);pos+=1
  assert r["assignments"]==expected and r["counts"]==counts and r["below"]==expected.count("below") and r["above"]==expected.count("above")
  assert r["declared"]==64 and r["in_range"]==sum(counts) and r["boundary"]=="left_closed_right_open_last_closed"
  assert list(map(F,r["edges"]))==edges and list(map(F,r["values"]))==v;fields+=64+64+7
  if prev is not None:assert prev==r
  prev=r
for mode in ("cli","stdio"):
 for x in [dict(edges=["0","0"],values=["0"]),dict(edges=["0","1"],values=[False]),dict(edges=["0","1"],values=["1"]*65),dict(edges=["0","1"],values=["1/0"])]:call(x,mode,True);neg+=1
print(json.dumps(dict(workloads=12,values=768,linear_membership_checks=checks,field_assertions=fields,positive=pos,refusals=neg,local_only=True,external_host=False)))
