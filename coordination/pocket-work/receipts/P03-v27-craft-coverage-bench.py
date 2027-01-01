"""Independent v27 mixed craft table reconciliation, exact Fraction oracle."""
import json,sys,subprocess,pathlib,random
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="math.ordinary_craft_pack_coverage"
rng=random.Random(2701)
def d(x):return f"{x//100}.{x%100:02}"
cases=[]; expected=[]; fields=0
for n,batches in [(0,0),(1,1),(2,0),(8,3),(21,2),(35,7),(50,11),(75,20),(100,30),(250,2),(499,3),(500,7)]:
 items=[];stock=[];oracle=[]
 for i in range(n):
  k=f"paper{i:03}";unit="sheet" if i%2==0 else "piece";p=rng.randrange(0,2345);z=rng.randrange(1,350)
  items.append(dict(id=k,unit=unit,per_batch=d(p),pack_size=d(z)))
  status=i%8;need=F(p*batches,100);size=F(z,100);avail=None
  if status!=0:
   s=dict(id=k,unit=unit)
   if status==1:s["unit"]="cm";s["available"]="0"
   if status==3:s["available"]=None
   if status==4:s["available"]=" "
   if status==5:s["available"]=False
   if status in (6,7):
    a=0 if status==6 else rng.randrange(0,3000);s["available"]=d(a);avail=F(a,100)
   stock.append(s)
  st=["absent_stock","unit_mismatch","missing_quantity","null_quantity","blank_quantity","invalid_quantity","planned","planned"][status]
  packs=0 if avail is None else max(0,-(-((need-avail)/size).numerator//((need-avail)/size).denominator))
  oracle.append((k,st,need,size,avail,packs))
 rng.shuffle(items);rng.shuffle(stock)
 cases.append(dict(batches=batches,items=items,stock=stock));expected.append(oracle)
def verify(out,oracle):
 global fields
 assert len(out["items"])==len(oracle)
 planned=total=0
 for r,(k,st,need,size,avail,packs) in zip(out["items"],oracle):
  assert r["id"]==k and r["status"]==st and F(r["required"])==need;fields+=3
  if avail is None:assert r["plan"] is None;fields+=1;continue
  planned+=1;total+=packs;x=r["plan"]
  assert x["packs"]==packs and F(x["remaining"])==avail+packs*size-need and F(x["shortfall"])==max(0,need-avail) and F(x["pack_quantity"])==packs*size;fields+=4
 assert out["summary"]==dict(items=len(oracle),planned=planned,coverage=str(F(planned,len(oracle))) if oracle else None,unplanned=len(oracle)-planned,known_packs=total,all_items_planned=bool(oracle) and planned==len(oracle));fields+=6
bad=[dict(cases[-1],batches=True),dict(cases[2],items=cases[2]["items"]*2),dict(cases[4],stock=cases[4]["stock"]+[{"id":"unknown","unit":"sheet","available":"0"}]),dict(cases[1],items=[dict(cases[1]["items"][0],pack_size="0")])]
outputs=[]
for a,o in zip(cases,expected):
 r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30,check=True);x=json.loads(r.stdout);verify(x,o);outputs.append(x)
for a in bad:
 r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30);assert r.returncode and not r.stdout
q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}}]
for i,a in enumerate(cases+bad,2):q.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}})
r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=90,check=True);replies=list(map(json.loads,r.stdout.splitlines()))
assert len(replies)==len(q) and replies[0]["result"]["serverInfo"]["version"]=="27.0.0"
for i,z in enumerate(replies[1:]):
 if i<len(cases):
  x=json.loads(z["result"]["content"][0]["text"]);verify(x,expected[i]);assert x==outputs[i]
 else:assert z["error"]["code"]==-32602
print(json.dumps(dict(workloads=len(cases),declared_rows=sum(map(len,expected)),positive=2*len(cases),refusals=2*len(bad),exact_fields=fields,exact_transport_parity=True)))
