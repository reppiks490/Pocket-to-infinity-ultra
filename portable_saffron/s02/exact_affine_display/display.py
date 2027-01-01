"""Exact rational point-to-decimal presentation; never replace exact coords."""
from fractions import Fraction as F
import json,sys
from affine import evaluate as transform
def round_value(v,p,mode):
 m=10**p;n=abs(v)*m;q,r=divmod(n.numerator,n.denominator)
 if mode not in ('half_even','half_up'):raise ValueError('invalid mode')
 if 2*r>n.denominator or (2*r==n.denominator and (mode=='half_up' or q%2)):q+=1
 if v<0:q=-q
 s=str(abs(q)).zfill(p+1)
 return ('-' if q<0 else '')+(s if not p else s[:-p]+'.'+s[-p:])
def present(points,places,mode):
 if type(places) is not int or not 0<=places<=32 or mode not in ('half_even','half_up'):raise ValueError('invalid precision or mode')
 out=[];groups={}
 for i,p in enumerate(points):
  q=tuple(round_value(F(x),places,mode) for x in p)
  errors=[str(F(d)-F(x)) for d,x in zip(q,p)]
  out.append(dict(exact=p,display=list(q),display_minus_exact=errors))
  groups.setdefault(q,[]).append(i)
 collisions=[dict(display=list(k),indices=idx) for k,idx in groups.items() if len({tuple(points[i]) for i in idx})>1]
 return dict(places=places,mode=mode,rows=out,distinct_exact_points=len({tuple(x) for x in points}),distinct_display_points=len(groups),display_collisions=collisions)
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'matrix','points','places','mode'}:raise ValueError('invalid schema')
 r=transform({k:o[k] for k in ('matrix','points')});r['presentation']=present(r['transformed'],o['places'],o['mode']);return r
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
