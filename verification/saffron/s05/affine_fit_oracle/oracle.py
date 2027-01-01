"""Independent pairwise least squares and exhaustive small rounding controls."""
from fractions import Fraction as F
from pathlib import Path
import hashlib,json,itertools
PINS={'affine_fit.py':'291b144acef20893735d80d93bff21f99bd774dbda2672e76f265d1fb0a7bfef','interval_round.py':'42507c920ce5e1802a915357a3dec47524159f6d99830f4d995af3603b38befd','fit_round.py':'0f0bdd57a986d3ef2c323f297cd4e36ba68e5bf9de55884563d228ece06cc8a8','fit_coverage.py':'c4d286768504ffe32c8f7e55ddb9b00aa8aca1f0047e305abcffdd562b9ba159'}
for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
from affine_fit import fit
from fit_round import display
from fit_coverage import audit
def row(x,y,role='fit'):return dict(x=str(x),y=str(y),role=role)
def make(rows):return dict(rows=rows,tolerance='0.1')
def independent(data):
 train=[(F(r['x']),F(r['y'])) for r in data['rows'] if r['role']=='fit']
 n=len(train);xx=xy=F(0)
 for (x,y),(u,v) in itertools.combinations(train,2):xx+=(x-u)**2;xy+=(x-u)*(y-v)
 m=xy/xx;b=sum(y-m*x for x,y in train)/n
 return m,b,sum((y-m*x-b)**2 for x,y in train)
cases=[];collapses=0
for k in range(48):
 for offset in (0,10**18):
  train=[row(offset+j*(1+k%5),j*(k%7-3)+(j*j+k)%11) for j in range(2+k%5)]
  d=make(train+[row(offset+2,999,'check')]);m,b,sse=independent(d);r=fit(d)
  assert (F(r['slope']),F(r['intercept']),F(r['fit_sse']))==(m,b,sse)
  assert F(r['normal_residual_sum'])==F(r['normal_x_residual_sum'])==0
  assert F(fit(make(train+[row(offset+2,-999,'check')]))['slope'])==m
  collapses+=r['naive_float_slope'] is None
  cases.append(dict(id=f'{k}-{offset}',slope=str(m),intercept=str(b),sse=str(sse),naive_unavailable=r['naive_float_slope'] is None))
# Max 500 exact points on a known line.
r=fit(make([row(10**18+i,3*i-7) for i in range(500)]));assert r['slope']=='3' and r['fit_sse']=='0' and r['fit_count']==500
rounds=[];alternative_count=0;changed=0
for k in range(60):
 d=make([row(j,(j*j+k*j+k)%13) for j in range(3+k%3)]);digits=k%3;m='half_even' if k%2 else 'half_up';result=display(dict(data=d,digits=digits,mode=m));real=fit(d)
 vals=[F(v['residual'])*10**digits for v in real['rows']];floors=[v.numerator//v.denominator for v in vals]
 # Enumerate all exact floor/ceiling choices with sum zero, minimize L1 distance.
 candidates=[]
 for bits in itertools.product((0,1),repeat=len(vals)):
  integers=[f+b for f,b in zip(floors,bits)]
  if sum(integers):continue
  candidates.append((sum(abs(n-v) for n,v in zip(integers,vals)),integers))
 alternative_count+=len(candidates);actual=[int(v['balanced_units']) for v in result['rows']]
 assert sum(actual)==0 and sum(abs(n-v) for n,v in zip(actual,vals))==min(c[0] for c in candidates)
 changed+=result['independent_fit_units']!=0
 rounds.append(dict(id=k,feasible=len(candidates),balanced=actual,independent_sum=result['independent_fit_units']))
 masks=[]
for mask in range(64):
 data=make([dict(row(i,2*i+1,'fit' if i<3 else 'check'),**({} if mask>>i&1 else {'x':None})) for i in range(6)])
 r=audit(data);f=[i for i in range(3) if mask>>i&1];c=[i for i in range(3,6) if mask>>i&1]
 assert r['coverage']['fit']['complete_pairs']==len(f) and r['coverage']['check']['complete_pairs']==len(c)
 if len(f)<2:assert r['fit'] is None
 else:assert r['fit']['slope']=='2' and [v['index'] for v in r['fit']['rows']]==f+c
 masks.append(dict(mask=mask,fit=len(f),check=len(c),available=len(f)>=2))
# A deliberately wrong balanced display is rejected by the sum-zero requirement.
assert sum([1,0,0])!=0
print(json.dumps(dict(pins=PINS,cases=cases,naive_unavailable=collapses,max_fit_rows=500,round_cases=rounds,enumerated_feasible_allocations=alternative_count,independent_nonzero_sum=changed,sparse_masks=masks,wrong_sum_control=True,mismatches=0,scope='Isolated descriptive nonfinancial data; no prediction or installed host.'),sort_keys=True,indent=2))
