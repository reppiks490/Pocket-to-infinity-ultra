"""Independent typed sparse abstract polynomial CSV ledger check, no import."""
import pathlib,sys,hashlib,json,random,subprocess,csv,io
from fractions import Fraction as F
root=pathlib.Path(sys.argv[1]).resolve();sys.path.insert(0,str(root))
from poly_csv import export
for n,h in {"poly_csv.py":"bfa1a41b2820c7fa3d83e8364ce2bdd9e702ba9d8e7b72ad2d10fd50324363f5","poly_coverage.py":"90f6215a4d794590878a23f41a0f6ab8e41e26e7cc3b7192026ff9d40030fd5b","poly_interp.py":"db94100a897655e112e5c5b96168de777d1b228fa87fdab2ef1e2d964a2e99bf"}.items():assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h
rng=random.Random(824);cases=fields=0
def lag(p,x):
 y=F(0)
 for i,(xi,yi) in enumerate(p):
  a=yi
  for j,(xj,_) in enumerate(p):
   if i!=j:a*=(x-xj)/(xi-xj)
  y+=a
 return y
for n in [2,3,12,12]+[rng.randrange(2,13) for _ in range(80)]:
 points=[];states=[];known=[]
 for i in range(n):
  row={};a=(i+cases)%7 if cases%6 else 0
  sx,sy=[("observed","observed"),("observed","null"),("absent","observed"),("observed","blank"),("observed","invalid"),("observed","invalid"),("observed","observed")][a]
  for k,st,v in (("x",sx,str(i)),("y",sy,str(i*i))):
   if st!="absent":row[k]={"observed":v,"null":None,"blank":" ","invalid":False if a==4 else '雪,\r\n\"literal\"'}[st]
  if sx==sy=="observed":known.append((F(i),F(i*i)))
  points.append(row);states.append((sx,sy))
 q=[F(-1),F(n),*[F(rng.randrange(0,2*n),2) for _ in range(62)]];a=dict(points=points,queries=list(map(str,q)));s=export(a);rows=list(csv.DictReader(io.StringIO(s,newline="")));cases+=1
 assert all(len(r)==13 for r in rows) and s.startswith('"kind","scope","index"') and s.endswith("\r\n")
 status="insufficient_complete_nodes" if len(known)<2 else "complete" if len(known)==n else "unknown_incomplete";assert rows[0]["status"]==status
 coverage={r["metric"]:r["metric_value"] for r in rows if r["kind"]=="coverage"}
 assert coverage=={"declared":str(n),"observed_x":str(sum(x=="observed" for x,y in states)),"observed_y":str(sum(y=="observed" for x,y in states)),"complete":str(len(known)),"complete_fraction":str(F(len(known),n))};fields+=5
 src=[r for r in rows if r["kind"]=="source"];assert len(src)==n
 for i,(r,(sx,sy)) in enumerate(zip(src,states)):
  assert r["index"]==str(i) and r["x_state"]==sx and r["y_state"]==sy and r["status"]==("complete" if sx==sy=="observed" else "incomplete");fields+=4
  for k,st in (("x",sx),("y",sy)):
   raw=r[k+"_raw"]
   if st=="absent":assert raw==""
   else:assert raw.startswith("json:") and json.loads(raw[5:])==points[i][k]
   assert r[k]==(str(F(points[i][k])) if st=="observed" else "");fields+=2
 queries=[r for r in rows if r["kind"]=="query"];assert len(queries)==64
 scope="unavailable" if len(known)<2 else "complete" if len(known)==n else "known_subset"
 for i,(r,x) in enumerate(zip(queries,q)):
  y=lag(known,x) if len(known)>=2 and known[0][0]<=x<=known[-1][0] else None
  assert r["index"]==str(i) and r["scope"]==scope and F(r["x"])==x and json.loads(r["x_raw"][5:])==str(x)
  assert r["y"]==(str(y) if y is not None else "") and r["status"]==("unavailable" if len(known)<2 else "node" if x in [z[0] for z in known] else "interpolated" if y is not None else "outside_declared_nodes");fields+=6
 if len(known)>=2:
  cr=[r for r in rows if r["kind"]=="coefficient"];assert len(cr)==len(known)
  for i,(r,(x,y)) in enumerate(zip(cr,known)):assert r["index"]==str(i) and F(r["x"])==x and F(r["y"])==y;fields+=3
  for x,y in known:
   v=F(0);prod=F(1)
   for r in cr:v+=F(r["coefficient"])*prod;prod*=x-F(r["x"])
   assert v==y;fields+=1
base=json.loads((root/"example.json").read_text())
bad=[dict(base,points=[{}]),dict(base,points=[{}]*13),dict(base,queries=["x"]),dict(base,queries=["0"]*65),dict(base,points=[{"z":"0"},{}]),dict(base,extra=True)]
for a in bad:
 try:export(a)
 except ValueError:pass
 else:raise AssertionError(a)
r=subprocess.run([sys.executable,"-B",str(root/"poly_csv.py")],input=(root/"example.json").read_bytes(),capture_output=True,check=True);assert r.stdout==(root/"example.csv").read_bytes()
print(json.dumps(dict(cases=cases,exact_csv_fields=fields,refusals=len(bad),cli_exact=True,source_tests=4,max_queries=64)))
