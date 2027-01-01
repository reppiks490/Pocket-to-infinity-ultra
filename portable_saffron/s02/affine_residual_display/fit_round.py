"""Descriptive fit residual display: balance fit rows, never alter exact classification."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction as F
from affine_fit import fit,need,unique
from interval_round import closest,fmt
PINS={'affine_fit.py':'291b144acef20893735d80d93bff21f99bd774dbda2672e76f265d1fb0a7bfef','interval_round.py':'42507c920ce5e1802a915357a3dec47524159f6d99830f4d995af3603b38befd'}
def display(d):
 for p,h in PINS.items():need(hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()==h,'dependency mismatch')
 need(type(d) is dict and set(d)=={'data','digits','mode'},'schema');k,m=d['digits'],d['mode'];need(type(k) is int and 0<=k<=18 and m in ('half_even','half_up'),'display policy')
 a=fit(d['data']);scale=10**k;tol=F(a['tolerance']);vals=[F(v['residual'])*scale for v in a['rows']]
 ids=[i for i,v in enumerate(a['rows']) if v['role']=='fit'];base={i:vals[i].numerator//vals[i].denominator for i in ids};rem=-sum(base.values())
 need(0<=rem<=len(ids),'fit residual balance')
 for i in sorted(ids,key=lambda i:(-(vals[i]-base[i]),i))[:rem]:base[i]+=1
 rows=[]
 for i,v in enumerate(a['rows']):
  n=closest(vals[i],m);b=base.get(i);actual=v['within_tolerance'];rounded=abs(F(n,scale))<=tol
  rows.append(dict(index=i,role=v['role'],exact_residual=v['residual'],independent_units=str(n),independent_display=fmt(n,k),balanced_units=None if b is None else str(b),balanced_display=None if b is None else fmt(b,k),exact_within=actual,rounded_within=rounded,display_disagrees=actual!=rounded))
 return dict(digits=k,mode=m,exact_fit_residual_sum=a['normal_residual_sum'],independent_fit_units=sum(int(rows[i]['independent_units']) for i in ids),balanced_fit_units=sum(base.values()),display_disagreements=sum(r['display_disagrees'] for r in rows),rows=rows,scope='Balanced display fit residuals only; exact tolerance classifications and original fitted values unchanged. Equal remainder ties by input order.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input bound');print(json.dumps(display(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
