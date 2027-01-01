"""Exact set intersection of rounded labels assumed to describe one abstract number."""
from fractions import Fraction as F
import re,json,sys
from preimage import interval
def intersect(rows):
 if not rows:return dict(status='unknown',lower=None,upper=None,lower_closed=None,upper_closed=None,lower_binding_ids=[],upper_binding_ids=[])
 lo=max(F(r['lower']) for r in rows);hi=min(F(r['upper']) for r in rows)
 left=[r for r in rows if F(r['lower'])==lo];right=[r for r in rows if F(r['upper'])==hi]
 lc=all(r['lower_closed'] for r in left);hc=all(r['upper_closed'] for r in right)
 status='empty' if lo>hi or lo==hi and not(lc and hc) else 'point' if lo==hi else 'interval'
 return dict(status=status,lower=str(lo),upper=str(hi),lower_closed=lc,upper_closed=hc,lower_binding_ids=[r['id'] for r in left],upper_binding_ids=[r['id'] for r in right])
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'reports'} or not isinstance(o['reports'],list) or not 1<=len(o['reports'])<=64:raise ValueError('invalid schema/count')
 ids=set();rows=[]
 for r in o['reports']:
  if not isinstance(r,dict) or set(r)!={'id','display','places','mode'}:raise ValueError('invalid report schema')
  i=r['id']
  if not isinstance(i,str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,40}',i) or i in ids:raise ValueError('invalid or duplicate id')
  ids.add(i);rows.append(dict(id=i,**interval(r['display'],r['places'],r['mode'])))
 return dict(declared=len(rows),reports=rows,intersection=intersect(rows),assumption='same_abstract_original')
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
