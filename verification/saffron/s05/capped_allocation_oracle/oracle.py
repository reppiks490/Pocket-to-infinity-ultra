"""Independent saturation-set exact oracle and delivery completion enumeration."""
import hashlib,itertools,json,random
from fractions import Fraction as F
from pathlib import Path
P=Path(__file__).resolve().parent
pins={'capped_allocate.py':'daae3dcd71f6332344c65cb7593d4fabbf8056822310ad14b85bd826b6bcae42','allocation_observation.py':'18c1627861f9c74764b8d6952c026886a913f4b82e2b92aaf4415b0f02513d74'}
for name,h in pins.items():assert hashlib.sha256((P/name).read_bytes()).hexdigest()==h
from capped_allocate import allocate
from allocation_observation import audit
def ideal(rows,total):
 lo=[r['minimum'] for r in rows];cap=[r['maximum']-r['minimum'] for r in rows];w=[r['weight'] for r in rows]
 residual=total-sum(lo);answers=set()
 for flags in itertools.product((False,True),repeat=len(rows)):
  saturated=[i for i,b in enumerate(flags) if b];active=[i for i,b in enumerate(flags) if not b]
  left=residual-sum(cap[i] for i in saturated)
  if left<0:continue
  if not active:
   if left==0:answers.add(tuple(F(r['maximum']) for r in rows))
   continue
  lam=F(left,sum(w[i] for i in active))
  if any(lam*w[i]<cap[i] for i in saturated) or any(lam*w[i]>cap[i] for i in active):continue
  answers.add(tuple(F(lo[i])+min(F(cap[i]),lam*w[i]) for i in range(len(rows))))
 assert len(answers)==1,answers
 return next(iter(answers))
rng=random.Random(44105)
cases=[];wrong=0;completions=0;assignments=0
for j in range(150):
 rows=[]
 for i in range(4):
  lo=rng.randrange(3);rows.append(dict(id=chr(65+i),weight=rng.randrange(1,10),minimum=lo,maximum=lo+rng.randrange(5)))
 total=rng.randint(sum(r['minimum'] for r in rows),sum(r['maximum'] for r in rows))
 expected=ideal(rows,total);plan=dict(total=total,rows=rows)
 result=allocate(plan)
 assert tuple(F(x['ideal_exact']) for x in result['rows'])==expected
 # Explicit enumeration of all feasible integer outcomes; lexicographic preference in ties.
 legal=[p for p in itertools.product(*(range(r['minimum'],r['maximum']+1) for r in rows)) if sum(p)==total]
 def loss(p):return sum(abs(F(x)-y) for x,y in zip(p,expected))
 best=min(legal,key=lambda p:(loss(p),tuple(-x for x in p)))
 # Largest remainder can differ in exact L1 ties involving non-floors; require optimality, not lexicographic under unrelated ties.
 got=tuple(r['allocated'] for r in result['rows']);assert loss(got)==loss(best)
 assignments+=len(legal)
 naive=tuple(F(r['minimum'])+F((total-sum(z['minimum'] for z in rows))*r['weight'],sum(z['weight'] for z in rows)) for r in rows)
 wrong+=naive!=expected
 observed={}
 for r in rows:
  if rng.randrange(2):observed[r['id']]=rng.randint(0,r['maximum'])
 a=audit(dict(plan=plan,observations=[dict(id=k,delivered=v) for k,v in observed.items()]))
 possibilities=[(observed[r['id']],) if r['id'] in observed else range(r['maximum']+1) for r in rows]
 losses=[sum(max(0,g-v) for g,v in zip(got,p)) for p in itertools.product(*possibilities)]
 completions+=len(losses);s=a['summary']
 assert (s['shortfall_min'],s['shortfall_max'])==(min(losses),max(losses))
 assert s['known_delivered']==(sum(observed.values()) if observed else None)
 cases.append(dict(id=j,ideal=[str(v) for v in expected],allocated=list(got),legal=len(legal),completion_count=len(losses),shortfall=[min(losses),max(losses)]))
assert wrong>0
print(json.dumps(dict(pins=pins,cases=cases,case_count=len(cases),legal_integer_vectors=assignments,conditional_completions=completions,wrong_uncapped_denominator_detected=wrong,mismatches=0),indent=2,sort_keys=True))
