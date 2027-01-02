"""Independent native v84 formal polynomial scale invariance."""
import json,sys,pathlib,subprocess,random,itertools,hashlib
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="math.abstract_rational_polynomial_squarefree"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert not r.returncode,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="84.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

from fractions import Fraction as F
rng=random.Random(1634)
def conv(a,b):return [sum(a[i]*b[k-i] for i in range(len(a)) if 0<=k-i<len(b)) for k in range(len(a)+len(b)-1)]
def horner(p,x):
 y=F(0)
 for c in reversed(p):y=y*x+c
 return y
def a(p):return dict(coefficients_ascending=list(map(str,p)))
cases=[]
for i in range(12):
 x,y=rng.sample(list(range(-5,6)),2);p=[F(1)];groups={}
 for k,q in ((1,[F(-x),F(1)]),(2,[F(-y),F(1)]),(1+(i%2),[F(1+i%3),F(0),F(1)])):
  groups[k]=conv(groups.get(k,[F(1)]),q)
  for _ in range(k):p=conv(p,q)
 scale=F(-i-1,i+2);cases.append((p,[v*scale for v in p],scale,groups))
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 out=[]
 for p,q,scale,groups in cases:
  for poly,lead in ((p,F(1)),(q,scale)):
   z=call(a(poly),mode);assert F(z["leading_coefficient"])==lead and z["degree"]==len(poly)-1;checks+=2
   gs={f["multiplicity"]:list(map(F,f["coefficients_ascending"])) for f in z["factors"]};assert gs==groups;checks+=len(groups)
   for t in [F(j,3) for j in range(-15,16)]:
    v=lead
    for k,g in gs.items():v*=horner(g,t)**k
    assert v==horner(poly,t);checks+=1
   positive+=1;out.append(z)
 for q in ({},a([]),a(["0"]),a(["1"]*10),a([True]),a(["1/0"])):
  call(q,mode,True);negative+=1
 receipts.append(out)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_checks=checks,receipt_sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
