"""Independent exact decimal and direct binomial reference for abstract difference rounding."""
import sys,pathlib,json,random,math
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
sys.path.insert(0,str(pathlib.Path(sys.argv[1])))
from rounding import evaluate
rng=random.Random(1026);fields=cells=refusals=0
def fmt(x,p,m):
 with localcontext() as ctx:
  ctx.prec=400
  d=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_EVEN if m=="half_even" else ROUND_HALF_UP)
  return format(abs(d) if not d else d,"f")
def ref(v,k):
 return [sum((F((-1)**(k-i)*math.comb(k,i))*v[pos+i] for i in range(k+1)),F(0)) for pos in range(len(v)-k)]
for j in range(72):
 n=64 if j%3==0 else rng.randrange(2,65);order=min(8,n-1);p=[0,1,2,4,12,32][j%6];m=["half_even","half_up"][(j//6)%2]
 v=[F(rng.randrange(-200,201),2*10**p) if j%4==0 else F(rng.randrange(-10**8,10**8),rng.randrange(1,10**8)) for i in range(n)]
 q=dict(values=list(map(str,v)),order=order,places=p,mode=m);r=evaluate(q);early=[F(fmt(x,p,m)) for x in v]
 assert r["declared"]==n and r["max_order"]==order and r["places"]==p and r["mode"]==m;fields+=4
 for k in range(order+1):
  x=ref(v,k);a=ref(early,k);late=[fmt(z,p,m) for z in x];err=[z-y for z,y in zip(a,x)];bound=F(2**k,2*10**p);row=r["levels"][k]
  assert row["order"]==k and list(map(F,row["exact"]))==x and row["rounded_exact"]==late and list(map(F,row["rounded_inputs_first"]))==a and list(map(F,row["early_minus_exact"]))==err
  assert F(row["early_error_bound"])==bound and all(abs(e)<=bound for e in err) and row["different_display_count"]==sum(a[i]!=F(late[i]) for i in range(len(a)))
  fields+=4*len(a)+3;cells+=len(a)
good=dict(values=["0","1"],order=1,places=0,mode="half_even")
for bad in [dict(good,places=-1),dict(good,places=33),dict(good,places=True),dict(good,mode="floor"),dict(good,mode=False),dict(good,values=["0","1/0"]),dict(good,order=2),dict(good,extra=1)]:
 try:evaluate(bad)
 except ValueError:refusals+=1
 else:raise AssertionError("expected refusal")
print(json.dumps(dict(workloads=72,level_cells=cells,field_assertions=fields,refusals=refusals,scope="abstract supplied exact sequence rounding only")))
