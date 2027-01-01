"""Outward display bounds and certified nearest rounding for exact intervals."""
import json,sys,re
from fractions import Fraction as F
RAT=re.compile(r'-?(?:0|[1-9][0-9]{0,95})(?:/[1-9][0-9]{0,95})?\Z')
def need(c,m):
 if not c:raise ValueError(m)
def frac(x):
 need(type(x) is str and RAT.fullmatch(x),'bounded rational string');return F(x)
def fmt(n,k):
 sign='-' if n<0 else '';s=str(abs(n)).zfill(k+1)
 return sign+(s[:-k]+'.'+s[-k:] if k else s)
def closest(x,mode):
 sign=-1 if x<0 else 1;v=abs(x);n,rem=divmod(v.numerator,v.denominator)
 if rem*2>v.denominator or (rem*2==v.denominator and (mode=='half_up' or n%2)):n+=1
 return sign*n
def report(d):
 need(type(d) is dict and set(d)=={'lower','upper','digits','mode'},'schema')
 k,m=d['digits'],d['mode'];need(type(k) is int and 0<=k<=18 and m in ('half_even','half_up'),'rounding policy')
 a,b=frac(d['lower']),frac(d['upper']);need(a<=b,'reversed bounds');s=10**k;x,y=a*s,b*s
 l=x.numerator//x.denominator;u=-(-y.numerator//y.denominator);nl,nu=closest(x,m),closest(y,m)
 return dict(lower=str(a),upper=str(b),digits=k,mode=m,outward_lower=fmt(l,k),outward_upper=fmt(u,k),nearest_lower=fmt(nl,k),nearest_upper=fmt(nu,k),certified=fmt(nl,k) if nl==nu else None,status='certified' if nl==nu else 'ambiguous')
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate key');d[k]=v
 return d
if __name__=='__main__':
 try:
  raw=sys.stdin.read(10001);need(len(raw)<=10000,'input limit');print(json.dumps(report(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
