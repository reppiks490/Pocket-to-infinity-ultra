"""Independent sparse abstract interpolation coverage, exact subset-only oracle."""
import pathlib,sys,hashlib,json,random,subprocess
from fractions import Fraction as F
root=pathlib.Path(sys.argv[1]).resolve();sys.path.insert(0,str(root))
from poly_coverage import audit
for n,h in {"poly_coverage.py":"90f6215a4d794590878a23f41a0f6ab8e41e26e7cc3b7192026ff9d40030fd5b","poly_interp.py":"db94100a897655e112e5c5b96168de777d1b228fa87fdab2ef1e2d964a2e99bf"}.items():assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h
rng=random.Random(821);cases=fields=0
def lag(p,x):
 y=F(0)
 for i,(xi,yi) in enumerate(p):
  a=yi
  for j,(xj,_) in enumerate(p):
   if i!=j:a*= (x-xj)/(xi-xj)
  y+=a
 return y
for n in [2,3,12]+[rng.randrange(2,13) for _ in range(150)]:
 nodes=[];states=[];good=[];xs=[]
 for i in range(n):
  row={};sx,sy=[rng.choice(["absent","null","blank","invalid","observed","observed","observed"]) for _ in range(2)]
  if cases%6==0:sx=sy="observed"
  for k,st,v in (("x",sx,str(i)),("y",sy,str(i*i))):
   if st=="absent":continue
   row[k]={"null":None,"blank":" ","invalid":True,"observed":v}[st]
  if sx=="observed":xs.append(F(i))
  if sx==sy=="observed":good.append((F(i),F(i*i)))
  nodes.append(row);states.append((sx,sy))
 q=[F(i,2) for i in range(-2,2*n+2)];a=dict(points=nodes,queries=list(map(str,q)));r=audit(a);cases+=1
 assert r["coverage"]==dict(declared=n,observed_x=len(xs),observed_y=sum(y=="observed" for x,y in states),complete=len(good),complete_fraction=str(F(len(good),n)));fields+=5
 for i,((sx,sy),row) in enumerate(zip(states,r["rows"])):
  assert row["index"]==i and row["x"]["state"]==sx and row["y"]["state"]==sy and row["complete"]==(sx==sy=="observed");fields+=4
  for k,s in (("x",sx),("y",sy)):
   if s=="absent":assert "raw" not in row[k]
   else:assert row[k]["raw"]==nodes[i][k]
   fields+=1
 if len(good)<2:assert r["status"]=="insufficient_complete_nodes" and r["known"] is None and r["full"] is None;continue
 assert r["status"]==("complete" if len(good)==n else "unknown_incomplete") and (r["full"]==r["known"] if len(good)==n else r["full"] is None)
 for x,z in zip(q,r["known"]["queries"]):
  expected=lag(good,x) if good[0][0]<=x<=good[-1][0] else None
  assert F(z["x"])==x and z["y"]==(str(expected) if expected is not None else None) and z["status"]==("node" if x in [p[0] for p in good] else "interpolated" if expected is not None else "outside_declared_nodes");fields+=3
for p in [[{"x":"0","y":"0"},{"x":"0/2"},{"x":"1","y":"1"}],[{"x":"-0","y":None},{"x":"0","y":"2"}]]:
 r=audit(dict(points=p,queries=["0"]));assert r["status"]=="invalid_duplicate_x" and r["known"] is None and r["full"] is None
base=json.loads((root/"example.json").read_text())
bad=[dict(base,points=[{}]),dict(base,points=[{}]*13),dict(base,queries=["x"]),dict(base,queries=["0"]*65),dict(base,points=[{"z":"0"},{}]),dict(base,extra=True)]
for a in bad:
 try:audit(a)
 except ValueError:pass
 else:raise AssertionError(a)
r=subprocess.run([sys.executable,"-B",str(root/"poly_coverage.py")],input=(root/"example.json").read_bytes(),capture_output=True,check=True);assert r.stdout==(root/"example.expected.json").read_bytes()
print(json.dumps(dict(cases=cases,exact_fields=fields,refusals=len(bad),duplicate_x_controls=2,cli_exact=True,source_tests=4)))
