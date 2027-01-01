"""Conserve rounded signed area totals across exact curve segments."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction as F
PIN='3776966646359e6d92185182e18fc63fab16e939dede076e2287f6f5cac4f742'
if hashlib.sha256(Path(__file__).with_name('curve.py').read_bytes()).hexdigest()!=PIN:raise ValueError('curve source mismatch')
from curve import analyze,number,need,unique
def rounded(x,mode):
 sign=-1 if x<0 else 1;x=abs(x);q,r=divmod(x.numerator,x.denominator)
 return sign*(q+(2*r>x.denominator or (2*r==x.denominator and (mode=='half_up' or q%2))))
def display(q,places):
 s=str(abs(q)).zfill(places+1);return ('-' if q<0 else '')+(s if not places else s[:-places]+'.'+s[-places:])
def reconcile(a):
 need(type(a) is dict and set(a)=={'curve','places','mode'},'schema')
 p,m=a['places'],a['mode'];need(type(p) is int and 0<=p<=6 and m in ('half_even','half_up'),'rounding policy')
 result=analyze(a['curve']);xy=[(number(z['x']),number(z['y'])) for z in a['curve']['points']]
 areas=[(y+v)*(u-x)/2 for (x,y),(u,v) in zip(xy,xy[1:])]
 scale=10**p;scaled=[q*scale for q in areas];exact=sum(areas,F(0));assert str(exact)==result['area_exact']
 target=rounded(exact*scale,m);floor=[q.numerator//q.denominator for q in scaled];ind=[rounded(q,m) for q in scaled]
 order=sorted((i for i,q in enumerate(scaled) if q>floor[i]),key=lambda i:(-(scaled[i]-floor[i]),i))
 n=target-sum(floor);assert 0<=n<=len(order)
 wins=set(order[:n]);alloc=[f+(i in wins) for i,f in enumerate(floor)];assert sum(alloc)==target
 return dict(exact_area=str(exact),places=p,mode=m,rounded_total=display(target,p),independent_sum=display(sum(ind),p),independent_difference=display(sum(ind)-target,p),segments=[dict(segment=i,area_exact=str(q),independent_display=display(ind[i],p),conserved_display=display(alloc[i],p),remainder_award=i in wins) for i,q in enumerate(areas)],scope='Signed decimal display only; exact area authoritative; tie by segment order; half_up means away from zero at ties.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input bound');print(json.dumps(reconcile(json.loads(raw,object_pairs_hook=unique)),indent=2,sort_keys=True))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
