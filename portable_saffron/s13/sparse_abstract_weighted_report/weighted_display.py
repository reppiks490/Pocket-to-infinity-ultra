"""Exact directed decimal enclosure and certified common rounded display."""
from fractions import Fraction as F
from weighted_range import evaluate as compute
import json,sys
def fixed(q,p):
 sign='-' if q<0 else '';n=abs(q)
 if not p:return sign+str(n)
 return sign+str(n//10**p)+'.'+str(n%10**p).zfill(p)
def nearest(x,scale,mode):
 n=x*scale;sign=-1 if n<0 else 1;n=abs(n);q,r=divmod(n.numerator,n.denominator)
 return sign*(q+int(2*r>n.denominator or 2*r==n.denominator and (mode=='half_up' or q%2==1)))
def presentation(lo,hi,p,mode):
 if type(p) is not int or not 0<=p<=32 or mode not in ('half_even','half_up'):raise ValueError('invalid precision or mode')
 if lo is None:return dict(places=p,mode=mode,outward_minimum=None,outward_maximum=None,certified_display=None,display_status='undefined')
 a,b=F(lo),F(hi);s=10**p
 l=(a*s).numerator//(a*s).denominator;h=-((-(b*s).numerator)//(b*s).denominator)
 x,y=nearest(a,s,mode),nearest(b,s,mode)
 return dict(places=p,mode=mode,outward_minimum=fixed(l,p),outward_maximum=fixed(h,p),certified_display=fixed(x,p) if x==y else None,display_status='certified' if x==y else 'ambiguous')
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'rows','places','mode'}:raise ValueError('invalid schema')
 r=compute(dict(rows=o['rows']))
 return dict(result=r,presentation=presentation(r['minimum'],r['maximum'],o['places'],o['mode']))
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(raw)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
