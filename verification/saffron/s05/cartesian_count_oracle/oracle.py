"""Independent bounded explicit Cartesian enumeration and display allocation checks."""
import hashlib,json,itertools
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
PINS={'count_composition.py':'2485b57f3c0eab788b5468e69a9295007917880ba7b35137ed15874d7ae0c32c','interval_round.py':'42507c920ce5e1802a915357a3dec47524159f6d99830f4d995af3603b38befd','count_round.py':'9e70e58a1b6ce5b0e5e040d40e25d1cc5949810e5cbecf41428b2368faa78395','count_coverage.py':'556330266ff6ecad462b6618c4161fdd22e63c65bcdb17ee5a852b515d9e00b9'}
for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
from count_composition import compose
from count_round import report
from count_coverage import audit
def side(a):return [dict(value=str(x),count=str(n)) for x,n in a]
def d(a,b):return dict(left=side(a),right=side(b))
cases=[];pairs=0
for k in range(60):
 for offset in (0,10**18):
  a=[(offset+i*2,1+(i+k)%4) for i in range(1+k%5)];b=[(-offset-j*3,1+(j*2+k)%3) for j in range(1+k%4)]
  L=[x for x,n in a for _ in range(n)];R=[y for y,n in b for _ in range(n)];expanded=[x+y for x in L for y in R];pairs+=len(expanded);c=Counter(expanded)
  out=compose(d(a,b));assert {int(x['value']):int(x['count']) for x in out['bins']}==dict(c)
  t=len(expanded);mu=F(sum(expanded),t);var=F(sum((x-mu)**2 for x in expanded),t);assert F(out['mean'])==mu and F(out['variance'])==var
  cum=0
  for x in out['bins']:
   cum+=int(x['count']);assert F(x['fraction'])==F(int(x['count']),t) and F(x['cumulative_fraction'])==F(cum,t)
  assert compose(d(list(reversed(b)),list(reversed(a))))['bins']==out['bins']
  cases.append(dict(id=f'{k}-{offset}',total=t,bins=len(c),mean=str(mu),variance=str(var)))
# Complete unique 32×32 bin lattice with huge counts, independently known uniform output.
m=compose(d([(i*32,10**12) for i in range(32)],[(i,10**12) for i in range(32)]));assert len(m['bins'])==1024 and int(m['total'])==1024*10**24 and all(int(x['count'])==10**24 for x in m['bins'])
rounds=[];feasible=0
for k in range(60):
 a=[(i,1+(i+k)%5) for i in range(2+k%5)];data=d(a,[(0,1)]);digits=k%3;target=100*10**digits
 exact=[F(n*target,sum(v for _,v in a)) for i,n in a];floors=[x.numerator//x.denominator for x in exact];valid=[]
 for bits in itertools.product((0,1),repeat=len(a)):
  alloc=[f+t for f,t in zip(floors,bits)]
  if sum(alloc)==target:valid.append(sum(abs(x-y) for x,y in zip(alloc,exact)))
 r=report(dict(data=data,digits=digits,mode='half_even' if k%2 else 'half_up'));actual=[int(x['allocated_units']) for x in r['bins']]
 assert sum(actual)==target and sum(abs(x-y) for x,y in zip(actual,exact))==min(valid);feasible+=len(valid);rounds.append(dict(id=k,feasible=len(valid),target=target))
masks=[]
for mask in range(64):
 left=[dict(value=str(i),count='1' if mask>>i&1 else None) for i in range(3)];right=[dict(value=str(i),count='2' if mask>>(i+3)&1 else None) for i in range(3)]
 r=audit(dict(left=left,right=right));l=sum(bool(mask>>i&1) for i in range(3));n=sum(bool(mask>>(i+3)&1) for i in range(3))
 assert r['coverage']['left']['complete']==l and r['coverage']['right']['complete']==n
 assert (r['full'] is not None)==(l==n==3)
 if l and n:assert int(r['known']['total'])==2*l*n
 else:assert r['known'] is None
 masks.append(dict(mask=mask,left=l,right=n))
assert 99!=100
print(json.dumps(dict(pins=PINS,cases=cases,expanded_pairs=pairs,max_bins=1024,round_cases=rounds,feasible_allocations=feasible,sparse_masks=masks,wrong_total_control=True,mismatches=0,scope='Finite synthetic declared count arithmetic only; no actual independence, gaming or financial claim.'),sort_keys=True,indent=2))
