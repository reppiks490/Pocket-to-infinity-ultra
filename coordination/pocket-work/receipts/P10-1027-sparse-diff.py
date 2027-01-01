"""Independent sparse abstract sequence state and exact window oracle."""
import sys,pathlib,json,random,math
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from collections import Counter
sys.path.insert(0,str(pathlib.Path(sys.argv[1])))
from sparse_diff import evaluate
rng=random.Random(1027);fields=cells=known=refusals=0
def fmt(x,p,m):
 with localcontext() as ctx:
  ctx.prec=400
  d=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_EVEN if m=="half_even" else ROUND_HALF_UP)
  return format(abs(d) if not d else d,"f")
def ref(v,k):
 if any(a is None for a in v):return None
 return sum((F((-1)**(k-i)*math.comb(k,i))*v[i] for i in range(k+1)),F(0))
for j in range(72):
 n=64;k=8;p=[0,2,32][j%3];m=["half_even","half_up"][(j//3)%2]
 items=[];v=[];states=[]
 for i in range(n):
  state=["absent","null","blank","invalid","observed"][(j+i)%5] if i<25 else "observed"
  if j%12==0:state="observed"
  if j%12==1:state="absent"
  row={"id":str(i)};x=F(rng.randrange(-300,301),1000) if state=="observed" else None
  if state!="absent":row["value"]=str(x) if state=="observed" else None if state=="null" else " \t" if state=="blank" else 0 if i%2 else True
  items.append(row);states.append(state);v.append(x)
 q=dict(items=items,order=k,places=p,mode=m);r=evaluate(q);a=[F(fmt(x,p,m)) if x is not None else None for x in v];counts=Counter(states)
 assert r["states"]=={s:counts[s] for s in ("absent","null","blank","invalid","observed")} and r["observed"]==counts["observed"] and r["declared"]==n;fields+=3
 allknown=0
 for item,state,x,got in zip(items,states,v,r["records"]):
  assert got["id"]==item["id"] and got["state"]==state and got["value"]==(str(x) if x is not None else None)
  assert got["raw_json"]==(json.dumps(item["value"],ensure_ascii=True,sort_keys=True,separators=(",",":")) if "value" in item else None);fields+=4
 for level in range(k+1):
  row=r["levels"][level];qknown=changed=0;bound=F(2**level,2*10**p)
  for i,cell in enumerate(row["cells"]):
   assert cell["start"]==i and cell["end"]==i+level and cell["start_id"]==str(i) and cell["end_id"]==str(i+level);fields+=4;cells+=1
   x=ref(v[i:i+level+1],level);early=ref(a[i:i+level+1],level)
   if x is None:assert all(cell[key] is None for key in ("exact","rounded_exact","rounded_inputs_first","early_minus_exact","different_display"));fields+=5
   else:
    label=fmt(x,p,m);err=early-x;c=early!=F(label);qknown+=1;changed+=c
    assert F(cell["exact"])==x and cell["rounded_exact"]==label and F(cell["rounded_inputs_first"])==early and F(cell["early_minus_exact"])==err and cell["different_display"]==c and abs(err)<=bound;fields+=6
  assert row["known"]==qknown and row["declared"]==n-level and row["unavailable"]==n-level-qknown and row["different_display_count"]==changed and F(row["early_error_bound"])==bound
  fields+=5;allknown+=qknown
 assert r["known_cells"]==allknown and r["total_cells"]==540;known+=allknown;fields+=2
good=dict(items=[{"id":"a"},{"id":"b"}],order=1,places=0,mode="half_even")
for bad in [dict(good,items=[{"id":"a"}]*2),dict(good,items=[{"id":"a","other":0},{"id":"b"}]),dict(good,order=2),dict(good,places=33),dict(good,mode="floor"),dict(good,places=True),dict(good,items=[]),dict(good,extra=1)]:
 try:evaluate(bad)
 except ValueError:refusals+=1
 else:raise AssertionError("expected refusal")
print(json.dumps(dict(workloads=72,records=4608,level_cells=cells,known_cells=known,field_assertions=fields,refusals=refusals,scope="synthetic abstract window coverage; no inferred or bridged values")))
