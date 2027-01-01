"""Independent count cross-product and exact display enumeration oracle."""
from pathlib import Path
from fractions import Fraction as F
from itertools import product
import json,hashlib,random,math
PINS={'histogram_compare.py':'e817bde2c76c66db2fb5ba19a75e706ddcccbe92f2d0ae731886e3be338a2d02','histogram_round.py':'176b9e7071685a1ff272395ff466e4b5816cf6fa49dfd1a8cb2831a6f4861c95','histogram_coverage.py':'fef859c3cf8dc4e3393d52d249bfc75d50842e3f14dc9ac66163c38fdfad8fb9'}
for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
from histogram_compare import compare
from histogram_round import display
from histogram_coverage import audit
def mk(a,b,k=None):
 k=k or [f'c{i}'for i in range(len(a))];return dict(categories=k,left=dict(zip(k,map(str,a))),right=dict(zip(k,map(str,b))))
def tv(a,b):
 t,u=sum(a),sum(b);return F(sum(abs(x*u-y*t)for x,y in zip(a,b)),2*t*u)
def main():
 rng=random.Random(20270101);queries=variants=0
 for i in range(120):
  n=2+i%8;a=[rng.randrange(1,15)for _ in range(n)];b=[rng.randrange(1,15)for _ in range(n)]
  if i%2:a=[x+10**18 for x in a];b=[x+10**18 for x in b]
  d=mk(a,b);r=compare(d);v=tv(a,b);assert F(r['total_variation'])==v and F(r['share_overlap'])==1-v
  assert F(r['raw_jaccard'])==F(sum(min(x,y)for x,y in zip(a,b)),sum(max(x,y)for x,y in zip(a,b)))
  assert compare(mk([x*2 for x in a],[x*3 for x in b]))['total_variation']==r['total_variation']
  assert compare(mk(b,a))['total_variation']==r['total_variation']
  for row,x,y in zip(r['bins'],a,b):assert F(row['share_difference'])==F(y,sum(b))-F(x,sum(a));queries+=1
 for _ in range(60):
  n=rng.randrange(2,7);a=[rng.randrange(1,10)for _ in range(n)];b=[rng.randrange(1,10)for _ in range(n)];r=display(dict(data=mk(a,b),digits=0));assert sum(x['difference_units']for x in r['bins'])==0
  for side,v in [('left',a),('right',b)]:
   exact=[F(x*100,sum(v))for x in v];chosen=[int(x[f'{side}_display'])for x in r['bins']];opts=[z for z in product(*(sorted({math.floor(x),math.ceil(x)})for x in exact))if sum(z)==100];variants+=len(opts);assert tuple(chosen) in opts
   err=lambda z:sum(abs(x-y)for x,y in zip(z,exact));assert err(chosen)==min(map(err,opts))
 for mask in range(64):
  k=['a','b','c'];a={x:'1'for i,x in enumerate(k)if mask>>i&1};b={x:'2'for i,x in enumerate(k)if mask>>(i+3)&1};r=audit(dict(categories=k,left=a,right=b));p=set(a)&set(b);assert r['paired']==len(p);assert (r['full']is not None)==(mask==63);assert (r['known']is not None)==bool(p)
 assert tv([1,3],[2,6])==0 and compare(mk([1,3],[2,6]))['raw_jaccard']=='1/2'
 print(json.dumps(dict(cases=120,bin_crosschecks=queries,display_cases=60,display_feasible_variants=variants,sparse_masks=64,mismatches=0,raw_vs_share_disconfirmed=True,scope='actual isolated abstract count comparison only'),sort_keys=True,indent=2))
if __name__=='__main__':main()
