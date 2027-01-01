"""Independent v40 exact abstract layout round-trip benchmark: no physical or external claims."""
import sys,pathlib,subprocess,json,random
from fractions import Fraction as F
from collections import Counter
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_layout_affine"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),text=True,capture_output=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[dict(jsonrpc="2.0",id=1,method="initialize",params={"protocolVersion":"2025-11-25"}),dict(jsonrpc="2.0",id=2,method="tools/call",params={"name":name,"arguments":a})]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="40.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
rng=random.Random(40123);fields=pos=neg=0
for j in range(12):
 a,b,c,d,t,u=(F(rng.randint(-13,13),rng.randint(1,13)) for _ in range(6))
 while a*d==b*c:d+=1 if a else 0; a+=1 if not a else 0
 points=[(F(rng.randint(-30,30),rng.randint(1,13)),F(rng.randint(-30,30),rng.randint(1,13))) for _ in range(64)]
 matrix=[[str(a),str(b),str(t)],[str(c),str(d),str(u)]]
 q=dict(matrix=matrix,points=[list(map(str,p)) for p in points])
 prev=None
 for mode in ("cli","stdio"):
  r=call(q,mode);pos+=1
  assert F(r["determinant"])==a*d-b*c and r["inverse"] is not None
  for (x,y),(X,Y) in zip(points,r["transformed"]):
   assert F(X)==a*x+b*y+t and F(Y)==c*x+d*y+u;fields+=2
  back=call(dict(matrix=r["inverse"],points=r["transformed"]),mode);pos+=1
  assert [tuple(map(F,p)) for p in back["transformed"]]==points;fields+=128
  if prev is not None:assert prev==(r,back)
  prev=(r,back)
for mode in ("cli","stdio"):
 for x in [dict(matrix=[["1","0","0"],["0","1","0"]],points=[]),dict(matrix=[["1","0","0"],["0","1","0"]],points=[["0","1"]]*65),dict(matrix=[["1","0","0"],["0","1","0"]],points=[[False,"1"]]),dict(matrix=[["1/0","0","0"],["0","1","0"]],points=[["0","1"]])]:call(x,mode,True);neg+=1
print(json.dumps(dict(workloads=12,points=768,field_assertions=fields,positive=pos,refusals=neg,local_only=True,external_host=False,scope="synthetic abstract layout round-trip")))
