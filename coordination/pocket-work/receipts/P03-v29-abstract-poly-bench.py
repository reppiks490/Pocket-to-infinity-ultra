"""Independent native v29 exact abstract polynomial transport benchmark."""
import json,pathlib,sys,subprocess,random
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_polynomial_interpolation";rng=random.Random(2901)
cases=[];expected=[];fields=0
def poly(c,x):return sum((a*x**i for i,a in enumerate(c)),F(0))
for k,n in enumerate([2,3,4,5,6,7,8,9,10,11,12,12]):
 offset=10**18 if k==11 else 0
 xs=sorted(F(x,3) for x in rng.sample(range(-15,16),n))
 c=[F(rng.randrange(-4,5),7) for _ in range(n-1)]+[F(1,7)]
 points=[dict(x=str(x+offset),y=str(poly(c,x))) for x in xs];rng.shuffle(points)
 q=[xs[0]-1,xs[-1]+1,*xs,*[xs[0]+(xs[-1]-xs[0])*F(i,64-n-1) for i in range(1,64-n-1)]]
 assert len(q)<=64
 cases.append(dict(points=points,queries=[str(x+offset) for x in q]));expected.append((xs,c,q,offset))
def check(r,e):
 global fields
 xs,c,qs,o=e;assert r["degree"]==len(c)-1 and len(r["queries"])==len(qs) and len(r["nodes"])==len(xs)
 for x,row in zip(xs,r["nodes"]):assert F(row["x"])==x+o and F(row["y"])==poly(c,x);fields+=2
 for x,row in zip(qs,r["queries"]):
  assert F(row["x"])==x+o
  if x<xs[0] or x>xs[-1]:assert row["y"] is None and row["status"]=="outside_declared_nodes"
  else:assert F(row["y"])==poly(c,x) and row["status"]==("node" if x in xs else "interpolated")
  fields+=3
 if o:assert r["float_x_collision"]
bad=[dict(cases[0],points=[cases[0]["points"][0]]*2),dict(cases[0],queries=["1/0"]),dict(cases[0],queries=["0"]*65),dict(cases[0],queries=[1])]
out=[]
for a,e in zip(cases,expected):
 r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30,check=True);x=json.loads(r.stdout);check(x,e);out.append(x)
for a in bad:
 r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30);assert r.returncode and not r.stdout
q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}}]+[{"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}} for i,a in enumerate(cases+bad,2)]
r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=90,check=True);z=list(map(json.loads,r.stdout.splitlines()));assert z[0]["result"]["serverInfo"]["version"]=="29.0.0" and len(z)==len(q)
for i,r in enumerate(z[1:]):
 if i<len(cases):
  x=json.loads(r["result"]["content"][0]["text"]);check(x,expected[i]);assert x==out[i]
 else:assert r["error"]["code"]==-32602
print(json.dumps(dict(workloads=len(cases),query_rows=sum(len(x[2]) for x in expected),positive=2*len(cases),refusals=2*len(bad),exact_fields=fields,exact_transport_parity=True)))
