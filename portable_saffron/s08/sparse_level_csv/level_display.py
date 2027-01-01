"""Exact component display rounding; never merge rounded components."""
from fractions import Fraction as F
from level_set import evaluate as base
import json,sys
def fixed(v,p,m):
 n=abs(v)*10**p;q,r=divmod(n.numerator,n.denominator)
 if 2*r>n.denominator or (2*r==n.denominator and (m=='half_up' or q%2)):q+=1
 if v<0:q=-q
 s=str(abs(q)).zfill(p+1);return ('-' if q<0 else '')+(s if not p else s[:-p]+'.'+s[-p:])
def present(r,p,m):
 if type(p) is not int or not 0<=p<=32 or m not in ('half_even','half_up'):raise ValueError('invalid precision/mode')
 q=F(1,10**p);rows=[];previous=None
 for i,c in enumerate(r['components'],1):
  lo,hi=F(c['lower']),F(c['upper']);a,b=fixed(lo,p,m),fixed(hi,p,m);x,y=F(a),F(b)
  rows.append(dict(component=i,lower_display=a,upper_display=b,lower_error=str(x-lo),upper_error=str(y-hi),display_width=str(y-x),width_error=str((y-x)-(hi-lo)),collapsed_interval=lo<hi and x==y,touches_previous_display=previous is not None and x<=previous))
  previous=y
 return dict(places=p,mode=m,quantum=str(q),endpoint_error_bound=str(q/2),width_error_bound=str(q),rows=rows)
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'points','target','places','mode'}:raise ValueError('invalid schema')
 r=base({k:o[k] for k in ('points','target')});r['presentation']=present(r,o['places'],o['mode']);return r
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(raw)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
