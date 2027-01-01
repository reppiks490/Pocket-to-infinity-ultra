"""Independent typed ordinary craft inventory CSV verification, no spreadsheet import."""
import csv,io,json,hashlib,pathlib,sys,random,subprocess
from fractions import Fraction as F
d=pathlib.Path(sys.argv[1]).resolve();sys.path.insert(0,str(d))
from material_csv import export,verify
assert hashlib.sha256((d/"material_csv.py").read_bytes()).hexdigest()=="56c86d7fcce762b84db74141401ce8f310f2348a1508917170354f2424a22836"
assert hashlib.sha256((d/"material_batch.py").read_bytes()).hexdigest()=="b988e4d6ebbc6addf7eedb9ded005ea041c09611e733a3a25f778caed62f9e4c"
assert hashlib.sha256((d/"pack_plan.py").read_bytes()).hexdigest()=="2544ae70829cc7c0a1c5a89bec803637ad3dfb02193335b938452226ce59752d"
rng=random.Random(669);checks=cases=altered=0
def dec(x):return f"{x//100}.{x%100:02}"
headers="kind,id,unit,status,per_batch,required,pack_size,stock_unit,stock_type,stock_json,shortfall,packs,pack_quantity,remaining,detail_json".split(",")
for n,b in [(0,0),(1,0),(500,3),(500,9),(500,0)]+[(rng.randrange(1,40),rng.randrange(0,7)) for _ in range(45)]:
 items=[];stock=[];outs={};known=planned=0
 for i in range(n):
  k=f"paper{i:03}";unit="sheet";p=rng.randrange(0,1000);z=rng.randrange(1,500);need=F(p*b,100);size=F(z,100)
  items.append(dict(id=k,unit=unit,per_batch=dec(p),pack_size=dec(z)))
  a=i%11;val=None
  st=["absent_stock","missing_quantity","null_quantity","blank_quantity","invalid_quantity","invalid_quantity","invalid_quantity","invalid_quantity","unit_mismatch","planned","planned"][a]
  typ=["absent","missing","null","text","boolean","integer","number","text","text","text","text"][a]
  sv=["","","", " ",False,0,0.25,'雪,\r\n"quotes"', "1","0",dec(rng.randrange(0,500))][a]
  su="" if a==0 else ("piece" if a==8 else unit)
  if a:
   s=dict(id=k,unit=su)
   if a!=1:s["available"]=None if a==2 else sv
   stock.append(s)
  raw="" if a<2 else "json:"+json.dumps(None if a==2 else sv,ensure_ascii=True,sort_keys=True,separators=(",",":"))
  cal=[""]*4
  if a>=9:
   val=F(sv);short=max(F(0),need-val);q=short/size;packs=-(-q.numerator//q.denominator)
   cal=list(map(str,(short,packs,packs*size,val+packs*size-need)));known+=packs;planned+=1
  outs[k]=["item",k,unit,st,dec(p),str(need),dec(z),su,typ,raw,*cal,""]
 req=dict(batches=b,items=items,stock=stock)
 val=export(req);rows=list(csv.reader(io.StringIO(val,newline="")))
 assert rows[0]==headers and len(rows)==n+3 and all(len(r)==15 for r in rows)
 assert val.endswith("\r\n") and val.count("\r\n")==n+3
 assert json.loads(rows[1][-1][5:])==dict(batches=b,items=n,planned=planned,unplanned=n-planned,coverage=str(F(planned,n)) if n else None,known_packs=known,all_items_planned=bool(n) and planned==n)
 assert rows[2][-1].startswith("sha256:") and len(rows[2][-1])==71
 for r in rows[3:]:assert r==outs[r[1]];checks+=15
 assert [r[1] for r in rows[3:]]==sorted(outs)
 assert export(dict(req,items=list(reversed(items)),stock=list(reversed(stock))))==val
 assert verify(req,val) and not verify(req,val.replace("\r\n","\n")) and not verify(req,val+"\r\n");altered+=2
 cases+=1
a=json.loads((d/"example.json").read_text());run=subprocess.run([sys.executable,"-B",str(d/"material_csv.py")],input=(d/"example.json").read_bytes(),capture_output=True,check=True);assert run.stdout==(d/"example.csv").read_bytes()
for req in [dict(a,items=a["items"]+[a["items"][0]]),dict(a,stock=a["stock"]+[a["stock"][0]]),dict(a,batches=True),dict(a,stock=[dict(id="unknown",unit="sheet")]),dict(a,items=[dict(a["items"][0],pack_size="0")])]:
 try:export(req)
 except ValueError:pass
 else:raise AssertionError(req)
print(json.dumps(dict(cases=cases,exact_csv_fields=checks,altered_output_refusals=altered,input_refusals=5,cli_exact=True,columns=15,max_data_rows=502)))
