"""Exact descriptive attainable mean range for independent abstract closed boxes."""
from fractions import Fraction as F
import json,re,sys
def literal(s):
 if not isinstance(s,str) or len(s)>24 or not re.fullmatch(r'[+-]?[0-9]+(?:/[0-9]+|\.[0-9]+)?',s):raise ValueError('invalid rational')
 try:return F(s)
 except (ValueError,ZeroDivisionError):raise ValueError('invalid rational') from None
def parse(r):
 if not isinstance(r,dict) or set(r)!={'value_low','value_high','weight_low','weight_high'}:raise ValueError('invalid row')
 a,b,c,d=(literal(r[k]) for k in ('value_low','value_high','weight_low','weight_high'))
 if a>b or c<0 or c>d:raise ValueError('invalid interval')
 return a,b,c,d
def extreme(rows,high):
 # For a trial mean r, increasing w_i decreases the mean exactly when x_i<r.
 # Prefixes sorted in the improving direction therefore cover an extremum.
 v=sorted(((b if high else a,c,d) for a,b,c,d in rows),reverse=high)
 den=sum((c for _,c,d in v),F(0));num=sum((x*c for x,c,d in v),F(0));best=num/den if den else None
 for x,c,d in v:
  den+=d-c;num+=x*(d-c)
  if den:
   value=num/den
   if best is None or (value>best if high else value<best):best=value
 return best
def summarize(rows):
 wl=sum((r[2] for r in rows),F(0));wh=sum((r[3] for r in rows),F(0))
 lo=extreme(rows,False) if wh else None;hi=extreme(rows,True) if wh else None
 return dict(weight_low=str(wl),weight_high=str(wh),zero_total_possible=wl==0,positive_total_possible=wh>0,minimum=str(lo) if lo is not None else None,maximum=str(hi) if hi is not None else None,scope='conditional positive total, independent abstract closed boxes; no actual mean inferred')
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'rows'} or not isinstance(o['rows'],list) or not 1<=len(o['rows'])<=64:raise ValueError('expected 1..64 rows')
 rows=[parse(x) for x in o['rows']]
 return dict(count=len(rows),rows=[dict(zip(('value_low','value_high','weight_low','weight_high'),map(str,x))) for x in rows],**summarize(rows))
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(raw)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
