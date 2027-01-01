"""Exact display allocation of finite Cartesian count shares only."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction as F
from count_composition import compose,need,unique
from interval_round import closest,fmt
PINS={'count_composition.py':'2485b57f3c0eab788b5468e69a9295007917880ba7b35137ed15874d7ae0c32c','interval_round.py':'42507c920ce5e1802a915357a3dec47524159f6d99830f4d995af3603b38befd'}
def report(d):
 for p,h in PINS.items():need(hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()==h,'dependency mismatch')
 need(type(d)is dict and set(d)=={'data','digits','mode'},'schema');k,m=d['digits'],d['mode'];need(type(k)is int and 0<=k<=6 and m in ('half_even','half_up'),'display policy')
 a=compose(d['data']);target=100*10**k;v=[F(b['fraction'])*target for b in a['bins']];alloc=[x.numerator//x.denominator for x in v];rem=target-sum(alloc)
 need(0<=rem<=len(v),'allocation balance')
 for i in sorted(range(len(v)),key=lambda i:(-(v[i]-alloc[i]),i))[:rem]:alloc[i]+=1
 rows=[];cumulative=0;independent=0
 for i,b in enumerate(a['bins']):
  n=closest(v[i],m);independent+=n;cumulative+=alloc[i]
  rows.append(dict(value=b['value'],count=b['count'],exact_fraction=b['fraction'],independent_units=str(n),allocated_units=str(alloc[i]),allocated_display=fmt(alloc[i],k),cumulative_display=fmt(cumulative,k)))
 return dict(digits=k,mode=m,independent_total_units=independent,allocated_total_units=cumulative,target_units=target,bins=rows,scope='Display shares of finite declared counts only; exact counts/fractions unchanged. Largest remainder ties in ascending integer bin order.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input bound');print(json.dumps(report(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
