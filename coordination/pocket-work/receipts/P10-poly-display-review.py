"""Independent exact decimal display and signed residual oracle for abstract polynomials."""
import pathlib,sys,hashlib,json,random,subprocess
from fractions import Fraction as F
root=pathlib.Path(sys.argv[1]).resolve();sys.path.insert(0,str(root))
from poly_round import report
for n,h in {"poly_round.py":"6e95a102c22605d4aee54d88d2ac79af37e7b0a94ac626a5981deeccdc307c20","poly_interp.py":"db94100a897655e112e5c5b96168de777d1b228fa87fdab2ef1e2d964a2e99bf","interval_round.py":"42507c920ce5e1802a915357a3dec47524159f6d99830f4d995af3603b38befd"}.items():assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h
rng=random.Random(820);cases=fields=0
def oracle(y,k,mode):
 v=y*10**k;lo=v.numerator//v.denominator;hi=lo+1
 a=v-lo;b=hi-v
 if a<b:n=lo
 elif b<a:n=hi
 elif mode=="half_even":n=lo if lo%2==0 else hi
 else:n=lo if v<0 else hi
 s=str(abs(n)).zfill(k+1);disp=("-" if n<0 else "")+(s[:-k]+"."+s[-k:] if k else s)
 return disp,F(n,10**k)-y
for k in range(19):
 for mode in ("half_even","half_up"):
  for kind in ("linear","quadratic"):
   xs=[F(-2),F(0),F(2)];ys=xs if kind=="linear" else [x*x-F(1,2) for x in xs]
   q=[F(-3),F(-2),F(2),F(3),F(-1,2),F(1,2),F(1,3),F(-1,3),F(5,10**(k+1)),F(-5,10**(k+1))]+[F(rng.randrange(-200,201),100) for _ in range(54)]
   a=dict(data=dict(points=[dict(x=str(x),y=str(y)) for x,y in zip(xs,ys)],queries=list(map(str,q))),digits=k,mode=mode,tolerance="1/1000");r=report(a);cases+=1
   assert len(r["queries"])==64 and r["digits"]==k and r["mode"]==mode
   for x,z in zip(q,r["queries"]):
    assert F(z["x"])==x
    if abs(x)>2:assert z["status"]=="outside_declared_nodes" and all(z[v] is None for v in ("y","display","residual","within_tolerance"));fields+=5;continue
    y=x if kind=="linear" else x*x-F(1,2)
    disp,res=oracle(y,k,mode);assert F(z["y"])==y and z["display"]==disp and F(z["residual"])==res and z["within_tolerance"]==(abs(res)<=F(1,1000));fields+=4
   assert report(dict(a,data=dict(a["data"],points=list(reversed(a["data"]["points"])))))==r
base=json.loads((root/"example.json").read_text())
bad=[dict(base,digits=True),dict(base,digits=19),dict(base,mode="other"),dict(base,tolerance="-1"),dict(base,tolerance="1/0"),dict(base,data=dict(base["data"],queries=["0"]*65)),dict(base,extra=True)]
for a in bad:
 try:report(a)
 except ValueError:pass
 else:raise AssertionError(a)
r=subprocess.run([sys.executable,"-B",str(root/"poly_round.py")],input=(root/"example.json").read_bytes(),capture_output=True,check=True);assert r.stdout==(root/"example.expected.json").read_bytes()
print(json.dumps(dict(cases=cases,query_fields=fields,refusals=len(bad),cli_exact=True,source_tests=4,max_queries=64)))
