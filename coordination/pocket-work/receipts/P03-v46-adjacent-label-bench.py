"""Independent v46 adjacent label compatibility benchmark: no physical or external claims."""
import sys,pathlib,subprocess,json,random
from fractions import Fraction as F
from collections import Counter
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_rounded_label_preimage"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),text=True,capture_output=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[dict(jsonrpc="2.0",id=1,method="initialize",params={"protocolVersion":"2025-11-25"}),dict(jsonrpc="2.0",id=2,method="tools/call",params={"name":name,"arguments":a})]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="46.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from decimal import Decimal,localcontext,ROUND_HALF_UP,ROUND_HALF_EVEN
def fmt(x,p,m):
 with localcontext() as ctx:
  ctx.prec=400
  d=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_EVEN if m=="half_even" else ROUND_HALF_UP)
  return format(abs(d) if not d else d,"f")
pairs=checks=pos=neg=0
for p in [0,2,32]:
 for m in ["half_even","half_up"]:
  for n in [-1,10**70+1]:
   q=F(1,10**p);values=[n*q,(n+1)*q];labels=[fmt(x,p,m) for x in values];last=None;pairs+=1
   for mode in ("cli","stdio"):
    rows=[call(dict(display=l,places=p,mode=m),mode) for l in labels];pos+=2
    lo0,hi0=F(rows[0]["lower"]),F(rows[0]["upper"]);lo1,hi1=F(rows[1]["lower"]),F(rows[1]["upper"])
    assert hi0==lo1 and hi0-lo0==q and hi1-lo1==q and rows[0]["upper_closed"]!=rows[1]["lower_closed"]
    for j in range(-40,121):
     x=values[0]+q*F(j,80)
     for row,lab in zip(rows,labels):
      lo,hi=F(row["lower"]),F(row["upper"])
      inside=lo<x<hi or lo==x and row["lower_closed"] or hi==x and row["upper_closed"]
      assert inside==(fmt(x,p,m)==lab)
      checks+=1
    if last is not None:assert last==rows
    last=rows
for mode in ("cli","stdio"):
 for a in [dict(display="1e2",places=0,mode="half_up"),dict(display="-0.00",places=2,mode="half_even"),dict(display="0",places=-1,mode="half_even"),dict(display="0",places=0,mode=None),dict(display="0",places=0,mode="half_up",extra=1)]:call(a,mode,True);neg+=1
print(json.dumps(dict(adjacent_pairs=pairs,positive=pos,membership_checks=checks,refusals=neg,local_only=True,external_host=False,scope="synthetic adjacent abstract display labels with exact ownership of midpoint")))
