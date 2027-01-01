import random,json,hashlib
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_FLOOR,ROUND_CEILING
from pathlib import Path
from bounds import evaluate
from enclosure import evaluate as grid
from sparse_interval import evaluate as batch
OPS={"add":lambda x,y:x+y,"subtract":lambda x,y:x-y,"multiply":lambda x,y:x*y,"divide":lambda x,y:x/y}
def run():
 rng=random.Random(59);samples=0;bounds_cases=0;undefined=0;grid_cases=0;collapse=0
 for i in range(120):
  # Large common signed translations retain sub-unit differences exactly.
  n=(10**25 if i%2==0 else -10**25) if i<60 else 0
  l=F(n)+F(rng.randint(-30,10),7);h=l+F(rng.randint(0,12),11)
  r=F(rng.randint(-20,10),5);s=r+F(rng.randint(0,20),9)
  if float(l)==float(h) and l!=h:collapse+=1
  for op,fn in OPS.items():
   rec={"op":op,"left":[str(l),str(h)],"right":[str(r),str(s)]}
   a=evaluate(rec)
   if op=="divide" and r<=0<=s:
    assert a["bounds"] is None and a["status"]=="undefined_possible_zero";undefined+=1;continue
   # Independent dense finite lattice of exact rational members, including endpoints.
   v=[fn(l+(h-l)*F(j,8),r+(s-r)*F(k,8)) for j in range(9) for k in range(9)]
   lo,hi=min(v),max(v);assert list(map(F,a["bounds"]))==[lo,hi];samples+=len(v);bounds_cases+=1
   for p in (0,3,32):
    z=grid({"bounds":a["bounds"],"places":p});m=10**p
    with localcontext() as ctx:
     ctx.prec=220
     dl=Decimal(lo.numerator)/Decimal(lo.denominator)*Decimal(m)
     dh=Decimal(hi.numerator)/Decimal(hi.denominator)*Decimal(m)
     x=int(dl.to_integral_value(rounding=ROUND_FLOOR));y=int(dh.to_integral_value(rounding=ROUND_CEILING))
     il=int(dl.to_integral_value(rounding=ROUND_CEILING));iu=int(dh.to_integral_value(rounding=ROUND_FLOOR))
    assert list(map(F,z["outer"]))==[F(x,m),F(y,m)]
    assert z["grid_points"]==max(0,iu-il+1)
    assert (None if z["inner"] is None else list(map(F,z["inner"])))==(None if il>iu else [F(il,m),F(iu,m)])
    grid_cases+=1
 for mask in range(64):
  items=[]
  for i in range(6):
   row={"id":str(i),"op":"divide","left":["0","1"]}
   if mask>>i&1:row["right"]=["0","1"] if i%2 else ["1","2"]
   items.append(row)
  b=batch({"items":items,"places":2});o=mask.bit_count();u=sum(bool(mask>>i&1) for i in (1,3,5))
  assert b["both_observed"]==o and b["undefined"]==u and b["bounded"]==o-u
 wrong=[-1,1];c=evaluate({"op":"subtract","left":["0","1"],"right":["0","1"]});assert list(map(F,c["bounds"]))==list(map(F,wrong))
 # Correlated same-variable difference is zero; independent bounds deliberately wider.
 assert c["assumption"]=="independent_set_membership" and c["bounds"]!=["0","0"]
 return {"interval_inputs":120,"bounded_operations":bounds_cases,"undefined_divisions":undefined,"sampled_exact_pairs":samples,"decimal_grid_cases":grid_cases,"sparse_masks":64,"float_endpoint_collapses":collapse,"dependent_zero_not_inferred":True,"mismatches":0,"source_sha256":{p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in ("bounds.py","enclosure.py","sparse_interval.py")}}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
