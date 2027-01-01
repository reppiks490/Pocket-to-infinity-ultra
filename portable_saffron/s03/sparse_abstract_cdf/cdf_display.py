"""Exact rounding audit of abstract CDF distance."""
from fractions import Fraction as F
from cdf_distance import evaluate as base
import json,sys
def fixed(v,p,m):
 n=abs(v)*10**p;q,r=divmod(n.numerator,n.denominator)
 if 2*r>n.denominator or (2*r==n.denominator and (m=='half_up' or q%2)):q+=1
 if v<0:q=-q
 s=str(abs(q)).zfill(p+1);return ('-' if q<0 else '')+(s if not p else s[:-p]+'.'+s[-p:])
def present(r,p,m):
 if type(p) is not int or not 0<=p<=32 or m not in ('half_even','half_up'):raise ValueError('invalid precision/mode')
 q=F(1,10**p);rows=[];estimate=F(0);bound=F(0)
 for row in r['rows']:
  a,b,d=(F(row[k]) if row[k] is not None else None for k in ('cdf_a','cdf_b','difference'))
  width=F(row['next_width']) if row['next_width'] is not None else None
  ad,bd,dd=(fixed(v,p,m) if v is not None else None for v in (a,b,d))
  diff=F(ad)-F(bd) if ad is not None else None
  if width is not None and diff is not None:estimate+=abs(diff)*width;bound+=q*width
  rows.append(dict(cdf_a_display=ad,cdf_b_display=bd,difference_display=dd,rounded_cdf_difference=str(diff) if diff is not None else None,difference_error=str(diff-d) if diff is not None else None))
 defined=r['cdf_area'] is not None
 exact=F(r['cdf_area']) if defined else None
 return dict(places=p,mode=m,quantum=str(q),area_display=fixed(exact,p,m) if defined else None,rounded_cdf_area=str(estimate) if defined else None,area_error=str(estimate-exact) if defined else None,area_error_bound=str(bound) if defined else None,rows=rows)
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'items','places','mode'}:raise ValueError('invalid schema')
 r=base({'items':o['items']});r['presentation']=present(r,o['places'],o['mode']);return r
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(raw)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
