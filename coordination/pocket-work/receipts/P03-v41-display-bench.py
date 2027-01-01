"""Independent v41 exact abstract layout label integrity benchmark: no physical or external claims."""
import sys,pathlib,subprocess,json,random
from fractions import Fraction as F
from collections import Counter
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_layout_display"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),text=True,capture_output=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[dict(jsonrpc="2.0",id=1,method="initialize",params={"protocolVersion":"2025-11-25"}),dict(jsonrpc="2.0",id=2,method="tools/call",params={"name":name,"arguments":a})]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="41.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from decimal import Decimal,localcontext,ROUND_HALF_UP,ROUND_HALF_EVEN
rng=random.Random(41123);fields=pos=neg=0
for j in range(12):
 n=[0,2,8,32][j%4];mode=['half_even','half_up'][(j//4)%2];offset=F(10**25 if j%3==0 else 0)
 values=[(offset+F(rng.randrange(-300,301),2*10**n),-offset+F(rng.randrange(-300,301),2*10**n)) for _ in range(60)]
 values.extend([values[0],values[0],(offset+F(1,100*10**n),-offset),(offset+F(2,100*10**n),-offset)])
 q=dict(matrix=[["1","0","0"],["0","1","0"]],points=[list(map(str,x)) for x in values],places=n,mode=mode)
 labels=[]
 with localcontext() as ctx:
  ctx.prec=200
  for p in values:
   row=[]
   for x in p:
    d=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-n),rounding=ROUND_HALF_UP if mode=="half_up" else ROUND_HALF_EVEN)
    row.append(format(abs(d) if not d else d,"f"))
   labels.append(tuple(row))
 groups={}
 for i,k in enumerate(labels):groups.setdefault(k,[]).append(i)
 want=[dict(display=list(k),indices=ix) for k,ix in groups.items() if len({values[i] for i in ix})>1]
 prev=None
 for transport in ("cli","stdio"):
  r=call(q,transport);pos+=1;pr=r["presentation"]
  assert [tuple(map(F,row)) for row in r["transformed"]]==values
  for v,(x,y),label in zip(pr["rows"],values,labels):
   assert v["display"]==list(label) and list(map(F,v["exact"]))==[x,y]
   assert list(map(F,v["display_minus_exact"]))==[F(label[0])-x,F(label[1])-y];fields+=6
  assert pr["display_collisions"]==want and pr["distinct_exact_points"]==len(set(values)) and pr["distinct_display_points"]==len(groups);fields+=3
  if prev is not None:assert prev==r
  prev=r
for transport in ("cli","stdio"):
 for x in [dict(q,places=33),dict(q,mode="floor"),dict(q,places=False),dict(q,points=[]),dict(q,points=[["1"*101,"0"]])]:call(x,transport,True);neg+=1
print(json.dumps(dict(workloads=12,points=768,field_assertions=fields,positive=pos,refusals=neg,local_only=True,external_host=False,scope="synthetic abstract decimal labels, high magnitude and ties")))
