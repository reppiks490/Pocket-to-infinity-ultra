"""Independent native v31 sparse abstract polynomial coverage benchmark."""
import json,pathlib,sys,subprocess,random
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_polynomial_coverage";rng=random.Random(3101)
cases=[];expected=[];fields=0
for k,n in enumerate([2,3,4,5,6,7,8,9,10,11,12,12]):
 rows=[];states=[];known=[]
 for i in range(n):
  x=F(i);y=x*x+1;a=(k+i)%6 if k!=11 else 0;r={}
  sx,sy=[("observed","observed"),("observed","null"),("absent","observed"),("observed","blank"),("observed","invalid"),("observed","observed")][a]
  for key,st,v in (("x",sx,str(x)),("y",sy,str(y))):
   if st!="absent":r[key]={"observed":v,"null":None,"blank":" ","invalid":False}[st]
  if sx==sy=="observed":known.append((x,y))
  states.append((sx,sy));rows.append(r)
 q=[F(-1),F(n),*list(map(F,range(n))),*[F(i,2) for i in range(2*n)]]
 a=dict(points=rows,queries=list(map(str,q)));cases.append(a);expected.append((states,known,q))
def lag(p,x):
 y=F(0)
 for i,(xi,yi) in enumerate(p):
  a=yi
  for j,(xj,_) in enumerate(p):
   if i!=j:a*=(x-xj)/(xi-xj)
  y+=a
 return y
def check(r,e):
 global fields
 st,p,q=e;n=len(st);assert r["coverage"]==dict(declared=n,observed_x=sum(x=="observed" for x,y in st),observed_y=sum(y=="observed" for x,y in st),complete=len(p),complete_fraction=str(F(len(p),n)));fields+=5
 for i,((x,y),row) in enumerate(zip(st,r["rows"])):assert row["index"]==i and row["x"]["state"]==x and row["y"]["state"]==y and row["complete"]==(x==y=="observed");fields+=4
 if len(p)<2:assert r["status"]=="insufficient_complete_nodes" and r["known"] is None and r["full"] is None;return
 assert r["status"]==("complete" if len(p)==n else "unknown_incomplete") and (r["full"]==r["known"] if len(p)==n else r["full"] is None)
 for x,z in zip(q,r["known"]["queries"]):
  y=lag(p,x) if p[0][0]<=x<=p[-1][0] else None
  assert F(z["x"])==x and z["y"]==(str(y) if y is not None else None) and z["status"]==("node" if x in [a[0] for a in p] else "interpolated" if y is not None else "outside_declared_nodes");fields+=3
bad=[dict(cases[0],points=[{}]),dict(cases[0],queries=["0"]*65),dict(cases[0],points=[{"x":[1]},{}]),dict(cases[0],points=[{"x":9007199254740992},{}])]
out=[]
for a,e in zip(cases,expected):
 r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30,check=True);x=json.loads(r.stdout);check(x,e);out.append(x)
for a in bad:
 r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30);assert r.returncode and not r.stdout
q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}}]+[{"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}} for i,a in enumerate(cases+bad,2)]
r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=90,check=True);z=list(map(json.loads,r.stdout.splitlines()));assert z[0]["result"]["serverInfo"]["version"]=="31.0.0" and len(z)==len(q)
for i,r in enumerate(z[1:]):
 if i<len(cases):
  x=json.loads(r["result"]["content"][0]["text"]);check(x,expected[i]);assert x==out[i]
 else:assert r["error"]["code"]==-32602
print(json.dumps(dict(workloads=len(cases),query_rows=sum(len(x[2]) for x in expected),positive=2*len(cases),refusals=2*len(bad),exact_fields=fields,exact_transport_parity=True)))
