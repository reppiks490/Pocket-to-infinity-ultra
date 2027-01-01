"""Independent exact abstract polynomial interpolation audit; no forecasts or physical models."""
import json,pathlib,sys,random,hashlib,subprocess
from fractions import Fraction as F
root=pathlib.Path(sys.argv[1]).resolve();sys.path.insert(0,str(root))
from poly_interp import interpolate
assert hashlib.sha256((root/"poly_interp.py").read_bytes()).hexdigest()=="db94100a897655e112e5c5b96168de777d1b228fa87fdab2ef1e2d964a2e99bf"
rng=random.Random(819);fields=cases=0
def monomial(c,x):return sum((a*x**i for i,a in enumerate(c)),F(0))
def lagrange(xs,ys,x):
 result=F(0)
 for i,(xi,yi) in enumerate(zip(xs,ys)):
  term=yi
  for j,xj in enumerate(xs):
   if i!=j:term*= (x-xj)/(xi-xj)
  result+=term
 return result
for n in [2,3,12,12]+[rng.randrange(2,13) for _ in range(110)]:
 xs=sorted(rng.sample(range(-25,26),n));xs=[F(x,7) for x in xs]
 deg=rng.randrange(n);coeff=[F(rng.randrange(-5,6),3) for _ in range(deg)]+[F(rng.choice([-3,-2,-1,1,2,3]),3)]
 ys=[monomial(coeff,x) for x in xs];p=[dict(x=str(x),y=str(y)) for x,y in zip(xs,ys)];rng.shuffle(p)
 q=[xs[0]-1,*xs,*[xs[0]+(xs[-1]-xs[0])*F(i,11) for i in range(1,11)],xs[-1]+1]
 a=dict(points=p,queries=list(map(str,q)));r=interpolate(a);cases+=1
 assert r["degree"]==deg and r["nodes"]==[dict(x=str(x),y=str(y)) for x,y in zip(xs,ys)]
 for z,x in zip(r["queries"],q):
  expected=lagrange(xs,ys,x) if xs[0]<=x<=xs[-1] else None
  assert z["x"]==str(x) and z["status"]==("node" if x in xs else "interpolated" if expected is not None else "outside_declared_nodes")
  assert z["y"]==(str(expected) if expected is not None else None)
  if expected is not None:
   assert expected==monomial(coeff,x)
   y=F(0);prod=F(1)
   for i,c in enumerate(r["coefficients"]):
    y+=F(c)*prod;prod*=x-xs[i]
   assert y==expected;fields+=2
  fields+=3
 assert interpolate(dict(a,points=list(reversed(p))))==r
offset=10**20;a=dict(points=[dict(x=str(offset+i),y=str(i*i)) for i in range(12)],queries=[str(offset+i) for i in range(12)])
r=interpolate(a);assert r["float_x_collision"] and r["degree"]==2 and [x["y"] for x in r["queries"]]==[str(i*i) for i in range(12)]
base=dict(points=[dict(x="0",y="0"),dict(x="1",y="1")],queries=["1/2"])
bad=[dict(base,points=[dict(x="0",y="0"),dict(x="0/2",y="1")]),dict(base,queries=["1/0"]),dict(base,queries=[1]),dict(base,queries=["1"]*65),dict(base,points=base["points"]*7),dict(base,queries=["9"*25]),dict(base,extra=True),dict(base,queries=["1.0"])]
for a in bad:
 try:interpolate(a)
 except ValueError:pass
 else:raise AssertionError(a)
r=subprocess.run([sys.executable,"-B",str(root/"poly_interp.py")],input=(root/"example.json").read_bytes(),capture_output=True,check=True);assert r.stdout==(root/"example.expected.json").read_bytes()
print(json.dumps(dict(cases=cases,exact_query_fields=fields,refusals=len(bad),large_offset_collision=True,cli_exact=True,source_tests=5)))
