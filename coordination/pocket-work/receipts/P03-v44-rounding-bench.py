"""Independent v44 sequence rounding benchmark benchmark: no physical or external claims."""
import sys,pathlib,subprocess,json,random
from fractions import Fraction as F
from collections import Counter
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_difference_rounding"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),text=True,capture_output=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[dict(jsonrpc="2.0",id=1,method="initialize",params={"protocolVersion":"2025-11-25"}),dict(jsonrpc="2.0",id=2,method="tools/call",params={"name":name,"arguments":a})]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="44.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from math import comb
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
def fmt(x,p,m):
 with localcontext() as ctx:
  ctx.prec=400
  d=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_EVEN if m=="half_even" else ROUND_HALF_UP)
  return format(abs(d) if not d else d,"f")
def ref(v,k):
 return [sum((F((-1)**(k-i)*comb(k,i))*v[pos+i] for i in range(k+1)),F(0)) for pos in range(len(v)-k)]
rng=random.Random(44123);fields=cells=pos=neg=0
for j in range(12):
 p=[0,2,8,32][j%4];m=["half_even","half_up"][(j//4)%2];n=64;k=8
 v=[F(rng.randrange(-200,201),2*10**p) if j%2 else F(10**20+i,3) for i in range(n)]
 q=dict(values=list(map(str,v)),order=k,places=p,mode=m);early=[F(fmt(x,p,m)) for x in v];prev=None
 expected=[(ref(v,l),ref(early,l)) for l in range(k+1)];cells+=sum(len(a) for a,b in expected)
 for mode in ("cli","stdio"):
  r=call(q,mode);pos+=1;assert r["declared"]==n and r["max_order"]==k and r["places"]==p and r["mode"]==m;fields+=4
  for l,(x,a) in enumerate(expected):
   late=[fmt(z,p,m) for z in x];err=[z-y for z,y in zip(a,x)];bound=F(2**l,2*10**p);row=r["levels"][l]
   assert row["order"]==l and list(map(F,row["exact"]))==x and row["rounded_exact"]==late and list(map(F,row["rounded_inputs_first"]))==a and list(map(F,row["early_minus_exact"]))==err
   assert F(row["early_error_bound"])==bound and all(abs(e)<=bound for e in err) and row["different_display_count"]==sum(a[i]!=F(late[i]) for i in range(len(a)));fields+=4*len(a)+3
  if prev is not None:assert prev==r
  prev=r
for mode in ("cli","stdio"):
 for bad in [dict(q,places=33),dict(q,places=True),dict(q,mode="floor"),dict(q,values=["0","1/0"]),dict(q,order=9)]:call(bad,mode,True);neg+=1
print(json.dumps(dict(workloads=12,input_values=768,level_cells=cells,field_assertions=fields,positive=pos,refusals=neg,local_only=True,external_host=False,scope="synthetic abstract exact sequence rounding")))
