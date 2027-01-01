"""Exact attainable totals of independently bounded abstract scalar quantities."""
from fractions import Fraction as F
import json,re,sys
def literal(s):
 if not isinstance(s,str) or len(s)>64 or not re.fullmatch(r'[+-]?[0-9]+(?:/[0-9]+|\.[0-9]+)?',s):raise ValueError('invalid rational')
 try:return F(s)
 except (ValueError,ZeroDivisionError):raise ValueError('invalid rational') from None
def bounds(row):
 if not isinstance(row,dict) or set(row)!={'lower','upper','lower_closed','upper_closed'} or type(row['lower_closed']) is not bool or type(row['upper_closed']) is not bool:raise ValueError('invalid interval')
 a,b=literal(row['lower']),literal(row['upper'])
 c,d=row['lower_closed'],row['upper_closed']
 if a>b or a==b and not(c and d):raise ValueError('empty interval')
 return a,b,c,d
def interval(a,b,c,d):return dict(lower=str(a),upper=str(b),lower_closed=c,upper_closed=d)
def sum_bounds(rows):
 a,b=F(0),F(0);c=d=True
 for lo,hi,lc,hc in rows:a+=lo;b+=hi;c=c and lc;d=d and hc
 return interval(a,b,c,d)
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'intervals','target'} or not isinstance(o['intervals'],list) or not 1<=len(o['intervals'])<=64:raise ValueError('expected 1..64 intervals and exact target')
 rows=[bounds(row) for row in o['intervals']];t=literal(o['target'])
 a=sum((r[0] for r in rows),F(0));b=sum((r[1] for r in rows),F(0))
 c=all(r[2] for r in rows);d=all(r[3] for r in rows)
 inside=a<t<b or t==a and c or t==b and d
 return dict(intervals=[interval(*r) for r in rows],count=len(rows),attainable_total=interval(a,b,c,d),target=str(t),compatible=inside,scope='independent supplied abstract scalar intervals; no inferred actual value')
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(raw)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
