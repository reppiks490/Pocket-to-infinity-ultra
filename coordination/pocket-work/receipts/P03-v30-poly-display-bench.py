"""Independent native v30 rounding/display benchmark over abstract rational curves."""
import json,pathlib,sys,subprocess,random
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_polynomial_display";rng=random.Random(3001)
cases=[];expected=[];fields=0
def curve(x,c):return sum((a*x**i for i,a in enumerate(c)),F(0))
def oracle(y,k,mode):
 v=y*10**k;l=v.numerator//v.denominator;h=l+1;a=v-l;b=h-v
 n=l if a<b else h if b<a else (l if l%2==0 else h) if mode=="half_even" else (l if v<0 else h)
 s=str(abs(n)).zfill(k+1);d=("-" if n<0 else "")+(s[:-k]+"."+s[-k:] if k else s);return d,F(n,10**k)-y
for i,(k,mode) in enumerate((k,m) for k in [0,1,2,6,12,18] for m in ("half_even","half_up")):
 xs=[F(-2),F(-1),F(0),F(1),F(2)];c=[F(rng.randrange(-4,5),3) for _ in range(4)]+[F(1,7)]
 q=[F(-3),F(3),*xs]+[F(rng.randrange(-200,201),100) for _ in range(57)]
 pts=[dict(x=str(x),y=str(curve(x,c))) for x in xs];rng.shuffle(pts)
 a=dict(data=dict(points=pts,queries=list(map(str,q))),digits=k,mode=mode,tolerance="1/1000");cases.append(a);expected.append((q,c,k,mode))
def check(r,e):
 global fields
 q,c,k,m=e;assert len(r["queries"])==64
 for x,z in zip(q,r["queries"]):
  assert F(z["x"])==x
  if abs(x)>2:
   assert z["status"]=="outside_declared_nodes" and all(z[v] is None for v in ("y","display","residual","within_tolerance"));fields+=6;continue
  y=curve(x,c);d,res=oracle(y,k,m)
  assert F(z["y"])==y and z["display"]==d and F(z["residual"])==res and z["within_tolerance"]==(abs(res)<=F(1,1000));fields+=5
bad=[dict(cases[0],digits=True),dict(cases[0],digits=19),dict(cases[0],tolerance="-1"),dict(cases[0],mode="other")]
out=[]
for a,e in zip(cases,expected):
 r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30,check=True);x=json.loads(r.stdout);check(x,e);out.append(x)
for a in bad:
 r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30);assert r.returncode and not r.stdout
q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}}]+[{"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}} for i,a in enumerate(cases+bad,2)]
r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=90,check=True);z=list(map(json.loads,r.stdout.splitlines()));assert z[0]["result"]["serverInfo"]["version"]=="30.0.0" and len(z)==len(q)
for i,r in enumerate(z[1:]):
 if i<len(cases):
  x=json.loads(r["result"]["content"][0]["text"]);check(x,expected[i]);assert x==out[i]
 else:assert r["error"]["code"]==-32602
print(json.dumps(dict(workloads=len(cases),query_rows=12*64,positive=2*len(cases),refusals=2*len(bad),exact_fields=fields,exact_transport_parity=True)))
