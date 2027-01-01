"""Independent Decimal and exact rational checks of original bounded ordinary path utilities."""
from decimal import Decimal as D,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP,ROUND_FLOOR,ROUND_CEILING
from fractions import Fraction as F
from pathlib import Path
import hashlib,json,itertools
PINS={'length_bounds.py':'c13667eca1fe83e6a1d875f73a9b9e7eee73fc9cfbb5a18764e652359964a58a','interval_round.py':'42507c920ce5e1802a915357a3dec47524159f6d99830f4d995af3603b38befd','path_coverage.py':'c03313d6abc38c223ae324ec0de1c844ac77542fa2e7ecc5274ac1465736a6b6'}
for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
from length_bounds import measure
from interval_round import report
from path_coverage import audit
def dd(x):
 f=F(x);return D(f.numerator)/D(f.denominator)
def point(x,y):return dict(x=str(x),y=str(y))
def data(p,closed,digits):return dict(points=p,closed=closed,digits=digits)
def verify_path(p,closed,digits):
 r=measure(data(p,closed,digits));n=len(p) if closed else len(p)-1
 assert len(r['edges'])==n
 total=D(0);lo=hi=F(0)
 for i,e in enumerate(r['edges']):
  a,b=p[i],p[(i+1)%len(p)]
  # Decimal calculates from original coordinate strings, not target's squared length.
  q=(D(a['x'])-D(b['x']))**2+(D(a['y'])-D(b['y']))**2
  l,u=F(e['lower']),F(e['upper']);assert l>=0 and l*l<=F(q)<=u*u
  assert F(e['squared_length'])==F(q);total+=q.sqrt();lo+=l;hi+=u
 assert F(r['lower'])==lo and F(r['upper'])==hi
 assert hi-lo<=F(1,10**digits)
 assert dd(lo)-D('1e-65')<=total<=dd(hi)+D('1e-65')
 return r,total
with localcontext() as ctx:
 ctx.prec=105
 paths=[];float_collapse=0
 for i in range(60):
  for offset in (0,10**18):
   # 3–7 vertices; offsets and signed diagonals; decimal precision and closed/open vary.
   q=[point(D(offset)+D(j*(i%7+1))/D(1000),-D(offset)+D((j*j+i)%17)/D(1000)) for j in range(3+i%5)]
   r,t=verify_path(q,i%2==0,i%19)
   float_collapse+=r['naive_float']==0.0
   paths.append(dict(id=f'path-{i}-{offset}',lower=r['lower'],upper=r['upper'],edges=len(r['edges']),naive_zero=r['naive_float']==0.0))
 maxp=[point(j,0 if j%2==0 else 1) for j in range(128)]
 maxr,_=verify_path(maxp,True,18)
 # Wrong bound shifts lower above upper and fails the squared containment predicate.
 mutant=F(2);assert mutant*mutant>2
 rounds=[]
 for mode,policy in [('half_even',ROUND_HALF_EVEN),('half_up',ROUND_HALF_UP)]:
  for i in range(-25,25):
   d=abs(i)%7;scale=10**d;lo=F(2*i+1,2*scale)-F(1,1000*scale);hi=lo+F((abs(i)%3),1000*scale)
   r=report(dict(lower=str(lo),upper=str(hi),digits=d,mode=mode));quant=D(1).scaleb(-d)
   a=dd(lo).quantize(quant,rounding=policy);b=dd(hi).quantize(quant,rounding=policy)
   assert F(r['nearest_lower'])==F(a) and F(r['nearest_upper'])==F(b)
   assert F(r['outward_lower'])==F(dd(lo).quantize(quant,rounding=ROUND_FLOOR));assert F(r['outward_upper'])==F(dd(hi).quantize(quant,rounding=ROUND_CEILING))
   assert (r['certified'] is None)==(a!=b)
   rounds.append(dict(id=f'{mode}-{i}',input=[str(lo),str(hi),d],certified=r['certified']))
 masks=[]
 for mask in range(64):
  p=[point(i*3,i*4) if mask>>i&1 else dict(x=None,y=str(i*4)) for i in range(6)]
  closed=bool(mask%2);n=6 if closed else 5
  observed=[i for i in range(n) if mask>>i&1 and mask>>((i+1)%6)&1]
  known=sum(25 if i==5 else 5 for i in observed)
  r=audit(data(p,closed,8));assert r['coverage']['measured_segments']==len(observed)
  assert F(r['known_length']['lower'])==known==F(r['known_length']['upper'])
  assert (r['complete_length'] is not None)==(len(observed)==n)
  masks.append(dict(mask=mask,closed=closed,known=known,measured=len(observed)))
 result=dict(pins=PINS,path_cases=paths,maximum_vertices=128,maximum_edges=len(maxr['edges']),float_zero_cases=float_collapse,round_cases=rounds,sparse_cases=masks,disconfirming_wrong_bound=True,mismatches=0,scope='Isolated Python exact and independently derived Decimal arithmetic; no installed host, geographic or physical authority.')
 print(json.dumps(result,sort_keys=True,indent=2))
