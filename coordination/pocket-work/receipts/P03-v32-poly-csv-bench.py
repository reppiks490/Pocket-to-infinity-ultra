"""Independent native v32 typed CSV abstract polynomial coverage benchmark."""
import csv,io,hashlib,json,pathlib,sys,subprocess,random
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="data.abstract_polynomial_coverage_csv";rng=random.Random(3101)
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
def check(r,e,a):
 global fields
 data=r["csv"];raw=data.encode();assert len(raw)==r["bytes"] and hashlib.sha256(raw).hexdigest()==r["sha256"];fields+=2
 reader=csv.DictReader(io.StringIO(data,newline=""));rows=list(reader);assert reader.fieldnames=="kind scope index x_state x_raw x y_state y_raw y coefficient status metric metric_value".split();fields+=13
 st,p,q=e;n=len(st);status="insufficient_complete_nodes" if len(p)<2 else "complete" if len(p)==n else "unknown_incomplete";assert rows[0]["status"]==status
 cov={z["metric"]:z["metric_value"] for z in rows if z["kind"]=="coverage"}
 assert cov==dict(declared=str(n),observed_x=str(sum(x=="observed" for x,y in st)),observed_y=str(sum(y=="observed" for x,y in st)),complete=str(len(p)),complete_fraction=str(F(len(p),n)));fields+=6
 src=[z for z in rows if z["kind"]=="source"];assert len(src)==n
 for i,((x,y),row) in enumerate(zip(st,src)):
  assert row["index"]==str(i) and row["x_state"]==x and row["y_state"]==y and row["status"]==("complete" if x==y=="observed" else "incomplete")
  for key,state in (("x",x),("y",y)):
   assert row[key+"_raw"]==("json:"+json.dumps(a["points"][i][key],ensure_ascii=False) if state!="absent" else "")
   assert row[key]==(str(F(a["points"][i][key])) if state=="observed" else "")
  fields+=8
 qry=[z for z in rows if z["kind"]=="query"];assert len(qry)==len(q)
 scope="unavailable" if len(p)<2 else "complete" if len(p)==n else "known_subset"
 for i,(x,z) in enumerate(zip(q,qry)):
  y=lag(p,x) if len(p)>=2 and p[0][0]<=x<=p[-1][0] else None
  s="unavailable" if len(p)<2 else "node" if x in [a[0] for a in p] else "interpolated" if y is not None else "outside_declared_nodes"
  assert F(z["x"])==x and z["x_raw"]=="json:"+json.dumps(str(x)) and z["index"]==str(i) and z["scope"]==scope and z["y"]==(str(y) if y is not None else "") and z["status"]==s;fields+=6
bad=[dict(cases[0],points=[{}]),dict(cases[0],queries=["0"]*65),dict(cases[0],points=[{"x":[1]},{}]),dict(cases[0],points=[{"x":9007199254740992},{}])]
out=[]
for a,e in zip(cases,expected):
 r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30,check=True);x=json.loads(r.stdout);check(x,e,a);out.append(x)
for a in bad:
 r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30);assert r.returncode and not r.stdout
q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}}]+[{"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}} for i,a in enumerate(cases+bad,2)]
r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=90,check=True);z=list(map(json.loads,r.stdout.splitlines()));assert z[0]["result"]["serverInfo"]["version"]=="32.0.0" and len(z)==len(q)
for i,r in enumerate(z[1:]):
 if i<len(cases):
  x=json.loads(r["result"]["content"][0]["text"]);check(x,expected[i],cases[i]);assert x==out[i]
 else:assert r["error"]["code"]==-32602
print(json.dumps(dict(workloads=len(cases),query_rows=sum(len(x[2]) for x in expected),positive=2*len(cases),refusals=2*len(bad),exact_fields=fields,exact_transport_parity=True)))
