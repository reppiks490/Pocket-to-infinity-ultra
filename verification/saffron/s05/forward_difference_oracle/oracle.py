"""Direct binomial-sum oracle independent of successive adjacent differences."""
from fractions import Fraction as F
from decimal import Decimal as D,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from math import comb
from pathlib import Path
import hashlib,random,json
from differences import evaluate
from rounding import evaluate as rounded
from sparse_diff import evaluate as sparse
def ref(v,j,i):
 w=v[i:i+j+1]
 if None in w:return None
 return sum(((-1)**(j-k)*comb(j,k)*x for k,x in enumerate(w)),F(0))
def display(x,p,mode):
 with localcontext() as c:
  c.prec=180
  y=(D(x.numerator)/D(x.denominator)).quantize(D(10)**-p,rounding=ROUND_HALF_EVEN if mode=='half_even' else ROUND_HALF_UP)
  if not y:y=abs(y)
  return format(y,f'.{p}f')
def run():
 rng=random.Random(63);checks=0;roundchecks=0;collapse=0;different=0
 for idx in range(120):
  n=rng.randint(3,18);order=rng.randint(1,min(8,n-1));p=idx%8;mode='half_even' if idx%2 else 'half_up'
  v=[F(10**30+i) for i in range(n)] if idx<60 else [F(rng.randint(-140,140),rng.randint(1,17)) for i in range(n)]
  o={'values':list(map(str,v)),'order':order};got=evaluate(o);r=rounded({**o,'places':p,'mode':mode})
  early=[F(display(x,p,mode)) for x in v]
  for j in range(order+1):
   z=[ref(v,j,i) for i in range(n-j)];a=[ref(early,j,i) for i in range(n-j)]
   assert got['levels'][j]['values']==list(map(str,z));checks+=len(z)
   q=r['levels'][j];late=[display(x,p,mode) for x in z]
   assert q['rounded_exact']==late and q['rounded_inputs_first']==list(map(str,a))
   assert q['early_minus_exact']==[str(u-w) for u,w in zip(a,z)]
   assert all(abs(u-w)<=F(2**j,2*10**p) for u,w in zip(a,z))
   different+=sum(x!=F(y) for x,y in zip(a,late));roundchecks+=len(z)
  if idx<60:assert all(float(b)-float(a)==0 for a,b in zip(v,v[1:]));collapse+=n-1
 masks=0;mask_cells=0
 for mask in range(64):
  v=[F(i*i,3) if mask&(1<<i) else None for i in range(6)]
  items=[{'id':str(i),**({'value':str(x)} if x is not None else {})} for i,x in enumerate(v)]
  r=sparse({'items':items,'order':5,'places':1,'mode':'half_even'})
  for j,lv in enumerate(r['levels']):
   z=[ref(v,j,i) for i in range(6-j)]
   assert [c['exact'] for c in lv['cells']]==[str(u) if u is not None else None for u in z]
   assert lv['known']==sum(u is not None for u in z);mask_cells+=len(z)
  masks+=1
 v=[F(i**8) for i in range(64)];r=evaluate({'values':list(map(str,v)),'order':8})
 assert r['total_cells']==540 and all(r['levels'][j]['values']==[str(ref(v,j,i)) for i in range(64-j)] for j in range(9))
 assert r['levels'][8]['values']==['40320']*56
 return {'source_sha256':{f:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in ('differences.py','rounding.py','sparse_diff.py')},'vectors':120,'binomial_comparisons':checks,'rounding_cell_comparisons':roundchecks,'different_early_late_cells':different,'naive_float_first_difference_losses':collapse,'sparse_masks':masks,'sparse_window_checks':mask_cells,'maximum_cells':540,'mismatches':0,'scope':'Isolated abstract index arithmetic; no physical derivatives, forecasts, or trading.'}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
