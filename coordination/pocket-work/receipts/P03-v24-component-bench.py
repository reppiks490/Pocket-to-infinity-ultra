"""Native v24 bounded fictional component workload; independent numeric reference."""
import pathlib,sys,json,subprocess,random
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
BASE=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
C="math.synthetic_weighted_component_coverage"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(BASE+["call",C],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":C,"arguments":a}}]
 r=subprocess.run(BASE+["mcp"],input="".join(json.dumps(q)+"\n" for q in qs),capture_output=True,text=True,timeout=30,check=True)
 init,z=map(json.loads,r.stdout.splitlines());assert init["result"]["serverInfo"]["version"]=="24.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def pct(x,t,k,mode):
 with localcontext() as ctx:
  ctx.prec=80
  y=(Decimal(x.numerator)*100/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-k),rounding=ROUND_HALF_EVEN if mode=="half_even" else ROUND_HALF_UP)
 return str(x*100),format(y,f".{k}f"),x*100>=t,y>=Decimal(t.numerator)/Decimal(t.denominator)
cases=[]
for seed,t,places,mode in [(1,"0",0,"half_even"),(2,"33.333",2,"half_up"),(3,"89.995",2,"half_even"),(4,"100",6,"half_up")]:
 rng=random.Random(seed);items=[];obs=[];states={};valid={}
 for i in range(500):
  name=f"part{i:03}";m=rng.choice([2,4,5,8,10,16,20,25,50,100]);w=rng.randrange(1,10001)
  items.append(dict(id=name,maximum=m,weight=w))
  st=["absent","missing","null","blank","invalid","observed","observed","observed","observed","observed"][i%10];states[name]=st
  if st=="absent":continue
  o={"id":name}
  if st=="null":o["earned"]=None
  elif st=="blank":o["earned"]=" "
  elif st=="invalid":o["earned"]=True
  elif st=="observed":
   o["earned"]=rng.randrange(m+1);valid[name]=F(o["earned"],m)
  obs.append(o)
 cases.append((dict(items=items,observations=obs,threshold_percent=t,places=places,mode=mode),states,valid))
results=[];pos=neg=checks=0
for m in ("cli","stdio"):
 got=[]
 for a,states,valid in cases:
  x=call(a,m);pos+=1;w={i["id"]:i["weight"] for i in a["items"]};tot=sum(w.values());ow=sum(w[k] for k in valid);known=sum((w[k]*v for k,v in valid.items()),F(0));s=x["summary"];t=F(a["threshold_percent"]);lo=known*100/tot;hi=(known+tot-ow)*100/tot
  assert len(x["items"])==500 and s["observed_items"]==250 and s["total_weight"]==tot and s["observed_weight"]==ow
  assert F(s["weight_coverage"])==F(ow,tot) and F(s["lower_percent"])==lo and F(s["upper_percent"])==hi
  assert s["threshold_state"]==("guaranteed_meets" if lo>=t else "guaranteed_below" if hi<t else "unresolved")
  for row in x["items"]:
   k=row["id"];assert row["status"]==states[k] and row["weight"]==w[k];checks+=2
   if k in valid:
    y=row["score"];assert tuple(y[j] for j in ["percent_exact","display_percent","meets_exact","meets_display"])==pct(valid[k],t,a["places"],a["mode"]);checks+=4
   else:assert row["score"] is None;checks+=1
  got.append(x)
  call(dict(a,items=a["items"]+[a["items"][0]]),m,True);neg+=1
  call(dict(a,observations=[{"id":"unknown","earned":1}]),m,True);neg+=1
 results.append(got)
assert results[0]==results[1]
print(json.dumps({"workloads":4,"components_each":500,"row_field_checks":checks,"positive":pos,"refusals":neg,"exact_transport_parity":True}))
