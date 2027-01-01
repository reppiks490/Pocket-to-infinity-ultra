"""Exact display rounding of descriptive concentration."""
from fractions import Fraction as F
from concentration import evaluate as evaluate_values
import json,sys
def fixed(x,p,m):
 q,r=divmod((x*10**p).numerator,(x*10**p).denominator);d=(x*10**p).denominator
 if 2*r>d or (2*r==d and (m=='half_up' or q%2)):q+=1
 s=str(q).zfill(p+1);return s if not p else s[:-p]+'.'+s[-p:]
def present(r,p,m):
 if type(p) is not int or not 0<=p<=32 or m not in ('half_even','half_up'):raise ValueError('invalid precision/mode')
 q=F(1,10**p);rows=[]
 for x in r['rows']:
  row=dict(rank=x['rank'])
  for k in ('population_share','cumulative_share'):
   v=F(x[k]) if x[k] is not None else None;d=fixed(v,p,m) if v is not None else None;row[k+'_display']=d;row[k+'_error']=str(F(d)-v) if d is not None else None
  rows.append(row)
 g=F(r['gini']) if r['gini'] is not None else None;gd=fixed(g,p,m) if g is not None else None
 return dict(places=p,mode=m,quantum=str(q),error_bound=str(q/2),gini_display=gd,gini_error=str(F(gd)-g) if gd is not None else None,rows=rows)
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'values','places','mode'}:raise ValueError('invalid schema')
 r=evaluate_values({'values':o['values']});r['presentation']=present(r,o['places'],o['mode']);return r
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(raw)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
