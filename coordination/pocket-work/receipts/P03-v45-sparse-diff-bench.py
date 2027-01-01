"""Independent v45 sparse difference benchmark: no physical or external claims."""
import sys,pathlib,subprocess,json,random
from fractions import Fraction as F
from collections import Counter
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_difference_coverage"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),text=True,capture_output=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[dict(jsonrpc="2.0",id=1,method="initialize",params={"protocolVersion":"2025-11-25"}),dict(jsonrpc="2.0",id=2,method="tools/call",params={"name":name,"arguments":a})]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="45.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from math import comb
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
def fmt(x,p,m):
 with localcontext() as ctx:
  ctx.prec=400
  d=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_EVEN if m=="half_even" else ROUND_HALF_UP)
  return format(abs(d) if not d else d,"f")
def direct(v,k,i):
 window=v[i:i+k+1]
 return None if None in window else sum((F((-1)**(k-t)*comb(k,t))*z for t,z in enumerate(window)),F(0))
rng=random.Random(45123);fields=cells=pos=neg=known=0
for j in range(12):
 p=[0,2,8,32][j%4];m=["half_even","half_up"][(j//4)%2];n=64;k=8
 v=[];items=[];states=[];raws=[]
 for i in range(n):
  z=F(rng.randrange(-201,201),2*10**min(p,8));a={"id":f"row-{i}"}
  typ=(i+j)%19
  if j==0 or typ>=4: state="observed";a["value"]=str(z);v.append(z)
  else:
   state=["absent","null","blank","invalid"][typ];v.append(None)
   if typ: a["value"]=[None,None," ","not-a-number"][typ]
  states.append(state);items.append(a);raws.append(json.dumps(a["value"],ensure_ascii=True,separators=(",",":")) if "value" in a else None)
 q=dict(items=items,order=k,places=p,mode=m);early=[F(fmt(x,p,m)) if x is not None else None for x in v]
 total=sum(n-l for l in range(k+1));known_ref=sum(direct(v,l,i) is not None for l in range(k+1) for i in range(n-l));cells+=total;known+=known_ref
 prev=None
 for mode in ("cli","stdio"):
  r=call(q,mode);pos+=1
  assert r["declared"]==n and r["observed"]==states.count("observed") and r["states"]=={s:states.count(s) for s in ["absent","null","blank","invalid","observed"]} and r["total_cells"]==total and r["known_cells"]==known_ref
  for i,row in enumerate(r["records"]):
   assert row==dict(id=items[i]["id"],state=states[i],raw_json=raws[i],value=str(v[i]) if v[i] is not None else None);fields+=4
  for l,row in enumerate(r["levels"]):
   bound=F(2**l,2*10**p);kc=dc=0
   for i,c in enumerate(row["cells"]):
    z=direct(v,l,i);e=direct(early,l,i)
    late=fmt(z,p,m) if z is not None else None
    changed=e!=F(late) if late is not None else None
    expected=dict(start=i,end=i+l,start_id=items[i]["id"],end_id=items[i+l]["id"],exact=str(z) if z is not None else None,rounded_exact=late,rounded_inputs_first=str(e) if e is not None else None,early_minus_exact=str(e-z) if z is not None else None,different_display=changed)
    assert c==expected;fields+=9;kc+=z is not None;dc+=bool(changed)
   assert row["known"]==kc and row["unavailable"]==n-l-kc and row["declared"]==n-l and row["order"]==l and F(row["early_error_bound"])==bound and row["different_display_count"]==dc;fields+=6
  if prev is not None:assert prev==r
  prev=r
for mode in ("cli","stdio"):
 for bad in [dict(q,places=33),dict(q,places=True),dict(q,mode="floor"),dict(q,items=[{"id":"a","value":"0"},{"id":"a","value":"7"}],order=1),dict(q,items=[{"id":"a","value":["0"]},{"id":"b","value":"7"}],order=1),dict(q,order=9)]:call(bad,mode,True);neg+=1
print(json.dumps(dict(workloads=12,input_values=768,level_cells=cells,known_cells=known,field_assertions=fields,positive=pos,refusals=neg,local_only=True,external_host=False,scope="synthetic abstract sparse difference coverage")))
