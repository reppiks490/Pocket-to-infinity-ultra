"""Independent finite abstract coefficient identities and exhaustive display controls."""
import json,hashlib,random,itertools
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as D,ROUND_HALF_EVEN,ROUND_HALF_UP,localcontext
PINS={'sequence_product.py':'ade677864a888e4278fc1dfa3580204a352fa977a305b1a6a468924a8eb68a28','sequence_round.py':'3f2a715b89942c324b88c003791e2165d78f3584c8c513bf5774c6e261542bc5','sequence_sparse.py':'93d1b2512e650cdfe91f7f5c1c16d09a84f64df8399c55bfb52d726c250d1159'}
def evaluate(a,x):
 v=F(0)
 for c in reversed(a):v=x*v+c
 return v
def main():
 for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 from sequence_product import product
 from sequence_round import display
 from sequence_sparse import audit
 rng=random.Random(5501);checks=0;terms=0;errors=0;variants=0;round_cases=0
 for case in range(120):
  a=[F(rng.randint(-50,50),rng.choice([1,2,4,5,8,10]))for _ in range(1+case%8)]
  b=[F(rng.randint(-50,50),rng.choice([1,2,4,5,8,10]))for _ in range(1+(case*3)%8)]
  if case%2==0:a=[F(10**18),F(1),F(-10**18)];b=[F(1)]*3
  expected=[F(0)]*(len(a)+len(b)-1)
  for i,L in enumerate(a):
   for j,R in enumerate(b):expected[i+j]+=L*R;terms+=1
  d=dict(left=list(map(str,a)),right=list(map(str,b)));r=product(d);actual=[F(z['exact'])for z in r['rows']];assert actual==expected
  for x in (-2,-1,0,1,2):assert evaluate(actual,x)==evaluate(a,x)*evaluate(b,x);checks+=1
  errors+=sum(z['float_error']is not None for z in r['rows'])
  if case<60 and len(expected)<=9:
   for mode,decimal_mode in [('half_even',ROUND_HALF_EVEN),('half_away',ROUND_HALF_UP)]:
    p=case%3;scale=10**p;v=[x*scale for x in expected]
    with localcontext() as c:
     c.prec=90;total=sum(v);target=int((D(total.numerator)/D(total.denominator)).to_integral_value(rounding=decimal_mode))
    options=[tuple(set((x//1,-((-x)//1))))for x in v];allrows=[z for z in itertools.product(*options)if sum(z)==target];assert allrows
    best=min(allrows,key=lambda z:(sum(abs(x-y)for x,y in zip(v,z)),tuple(-x for x in z)))
    out=display({**d,'places':p,'mode':mode});assert tuple(out['units'])==best;variants+=len(allrows);round_cases+=1
 mask_terms=0
 for mask in range(64):
  a=[F(0),F(-2),F(3)];b=[F(1),F(4),F(-1)];d=dict(left_count=3,right_count=3,left={str(i):str(x)for i,x in enumerate(a)if mask>>i&1},right={str(i):str(x)for i,x in enumerate(b)if mask>>(i+3)&1});q=audit(d)
  pairs=[[]for _ in range(5)]
  for i,L in enumerate(a):
   for j,R in enumerate(b):pairs[i+j].append(L*R if mask>>i&1 and mask>>(j+3)&1 else None)
  for z,values in zip(q['coefficients'],pairs):
   known=[x for x in values if x is not None];assert z['known_pairs']==len(known) and z['declared_pairs']==len(values) and z['known_sum']==(str(sum(known))if known else None) and z['full']==(str(sum(known))if len(known)==len(values)else None);mask_terms+=len(values)
 a=[F(1)]*32;b=[F(-1)]*32;r=product(dict(left=list(map(str,a)),right=list(map(str,b))));assert [F(z['exact'])for z in r['rows']]==list(map(F,[-x for x in list(range(1,33))+list(range(31,0,-1))]));assert r['sum']=='-1024'
 print(json.dumps(dict(product_cases=120,pair_products=terms,evaluation_identities=checks,float_error_coefficients=errors,rounding_cases=round_cases,feasible_variants=variants,sparse_masks=64,sparse_pairs=mask_terms,max_pairs=1024,max_coefficients=63,mismatches=0,scope='Actual isolated independent algebra/Decimal assertions, no physical or signal use'),sort_keys=True,indent=2))
if __name__=='__main__':main()
