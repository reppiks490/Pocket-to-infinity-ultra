"""Independent native v28 fictional craft CSV transport benchmark."""
import csv,io,json,sys,subprocess,pathlib,hashlib,random
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="data.ordinary_craft_pack_coverage_csv";rng=random.Random(2801)
def dec(n):return f"{n//100}.{n%100:02}"
cases=[];ex=[];fields=0
for n,b in [(0,0),(1,1),(8,2),(15,4),(25,1),(50,2),(100,3),(200,5),(300,7),(400,1),(499,3),(500,10)]:
 items=[];stock=[];rows={}
 for i in range(n):
  k=f"paper{i:03}";p=rng.randrange(0,3350);z=rng.randrange(1,500);need=F(p*b,100);size=F(z,100);items.append(dict(id=k,unit="sheet",per_batch=dec(p),pack_size=dec(z)));a=i%9
  st=["absent_stock","missing_quantity","null_quantity","blank_quantity","invalid_quantity","invalid_quantity","unit_mismatch","planned","planned"][a]
  typ=["absent","missing","null","text","boolean","text","text","text","text"][a]
  val=["","",None," ",False,"雪,\n\"quoted\"","0","0",dec(rng.randrange(0,2500))][a]
  su="" if a==0 else "piece" if a==6 else "sheet"
  if a:
   s=dict(id=k,unit=su)
   if a!=1:s["available"]=val
   stock.append(s)
  raw="" if a<2 else "json:"+json.dumps(val,ensure_ascii=True,separators=(",",":"))
  calc=[""]*4
  if a>=7:
   av=F(val);sh=max(F(0),need-av);q=sh/size;packs=-(-q.numerator//q.denominator);calc=list(map(str,(sh,packs,packs*size,av+packs*size-need)))
  rows[k]=["item",k,"sheet",st,dec(p),str(need),dec(z),su,typ,raw,*calc,""]
 rng.shuffle(items);rng.shuffle(stock);cases.append(dict(batches=b,items=items,stock=stock));ex.append(rows)
def check(o,rows):
 global fields
 s=o["csv"];raw=s.encode();assert o["sha256"]==hashlib.sha256(raw).hexdigest() and o["bytes"]==len(raw);r=list(csv.reader(io.StringIO(s,newline="")))
 assert len(r)==len(rows)+3 and all(len(x)==15 for x in r) and s.count("\r\n")==len(r)
 assert r[0]==list("kind,id,unit,status,per_batch,required,pack_size,stock_unit,stock_type,stock_json,shortfall,packs,pack_quantity,remaining,detail_json".split(","))
 assert [x[1] for x in r[3:]]==sorted(rows)
 for x in r[3:]:assert x==rows[x[1]];fields+=15
bad=[dict(cases[-1],batches=True),dict(cases[2],items=cases[2]["items"]*2),dict(cases[1],stock=[dict(id="unknown",unit="sheet")]),dict(cases[1],items=[dict(cases[1]["items"][0],pack_size="0")])]
out=[]
for a,e in zip(cases,ex):
 p=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30,check=True);x=json.loads(p.stdout);check(x,e);out.append(x)
for a in bad:
 p=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30);assert p.returncode and not p.stdout
q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}}]+[{"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}} for i,a in enumerate(cases+bad,2)]
p=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=90,check=True);r=list(map(json.loads,p.stdout.splitlines()));assert r[0]["result"]["serverInfo"]["version"]=="28.0.0" and len(r)==len(q)
for i,x in enumerate(r[1:]):
 if i<len(cases):
  o=json.loads(x["result"]["content"][0]["text"]);check(o,ex[i]);assert o==out[i]
 else:assert x["error"]["code"]==-32602
print(json.dumps(dict(workloads=len(cases),declared_rows=sum(map(len,ex)),positive=2*len(cases),refusals=2*len(bad),exact_csv_fields=fields,exact_transport_parity=True)))
