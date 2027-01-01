"""Independent coverage check for fictional ordinary paper, ribbon and craft packs."""
from fractions import Fraction as F
import json,random,sys,hashlib,subprocess
from pathlib import Path
root=Path(sys.argv[1]).resolve();sys.path.insert(0,str(root))
from material_batch import audit
assert hashlib.sha256((root/"material_batch.py").read_bytes()).hexdigest()=="b988e4d6ebbc6addf7eedb9ded005ea041c09611e733a3a25f778caed62f9e4c"
assert hashlib.sha256((root/"pack_plan.py").read_bytes()).hexdigest()=="2544ae70829cc7c0a1c5a89bec803637ad3dfb02193335b938452226ce59752d"
rng=random.Random(665);cases=fields=0
def dec(n):return f"{n//100}.{n%100:02d}"
for n,batches in [(0,0),(1,0),(500,4),(500,11),(500,0)]+[(rng.randrange(1,40),rng.randrange(0,7)) for _ in range(80)]:
 items=[];stock=[];expected={}
 for i in range(n):
  k=f"craft{i:03}";unit=rng.choice(["sheet","piece","cm"]);p=rng.randrange(0,400);z=rng.randrange(1,500)
  items.append(dict(id=k,unit=unit,per_batch=dec(p),pack_size=dec(z)))
  st=["absent_stock","unit_mismatch","missing_quantity","null_quantity","blank_quantity","invalid_quantity","planned","planned","planned","planned"][i%10]
  need=F(p*batches,100);value=None
  if st!="absent_stock":
   o=dict(id=k,unit="different" if st=="unit_mismatch" else unit)
   if st=="unit_mismatch":o["available"]="1"
   elif st=="null_quantity":o["available"]=None
   elif st=="blank_quantity":o["available"]=" "
   elif st=="invalid_quantity":o["available"]=True
   elif st=="planned":
    value=0 if i%4==0 else rng.randrange(0,500);o["available"]=dec(value)
   stock.append(o)
  expected[k]=(st,need,F(z,100),None if value is None else F(value,100))
 a=dict(batches=batches,items=items,stock=stock);got=audit(a);packs=planned=0
 for row in got["items"]:
  st,need,size,avail=expected[row["id"]];assert row["status"]==st and F(row["required"])==need;fields+=2
  x=row["plan"]
  if st!="planned":assert x is None;fields+=1;continue
  planned+=1;p=x["packs"];packs+=p;assert p>=0 and avail+p*size>=need and (p==0 or avail+(p-1)*size<need)
  assert F(x["remaining"])==avail+p*size-need and F(x["shortfall"])==max(0,need-avail) and F(x["pack_quantity"])==p*size;fields+=5
 assert got["summary"]==dict(items=n,planned=planned,coverage=str(F(planned,n)) if n else None,unplanned=n-planned,known_packs=packs,all_items_planned=n>0 and planned==n)
 assert audit(dict(a,items=list(reversed(items)),stock=list(reversed(stock))))==got
 cases+=1
a=json.loads((root/"example.json").read_text());bad=[dict(a,items=a["items"]+[a["items"][0]]),dict(a,stock=a["stock"]+[a["stock"][0]]),dict(a,batches=True),dict(a,stock=[{"id":"unknown","unit":"piece"}]),dict(a,items=[dict(a["items"][0],pack_size="0")]),dict(a,stock=[{"id":"i0","unit":"kg","available":float("inf")}]),dict(a,stock=[{"id":"i0","unit":"kg","available":[1]}])]
for x in bad:
 try:audit(x)
 except ValueError:pass
 else:raise AssertionError(x)
run=subprocess.run([sys.executable,"-B",str(root/"material_batch.py")],input=(root/"example.json").read_bytes(),capture_output=True,check=True)
assert json.loads(run.stdout)==json.loads((root/"example.expected.json").read_bytes())
print(json.dumps({"source_pr":665,"head":"9a5d188163507aa76aafcc1f747fc31843293439","cases":cases,"row_checks":fields,"reorder_cases":cases,"refusals":len(bad),"cli_exact":True,"scope":"fictional paper, ribbon, art supplies; no purchasing or actual material sourcing","source_sha256":hashlib.sha256((root/"material_batch.py").read_bytes()).hexdigest()}))
