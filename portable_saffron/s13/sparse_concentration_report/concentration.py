"""Exact descriptive concentration of abstract nonnegative observations."""
from fractions import Fraction as F
import re,json,sys
def literal(x):
 if not isinstance(x,str) or len(x)>24 or not re.fullmatch(r'[+]?[0-9]+(?:/[0-9]+|\.[0-9]+)?',x):raise ValueError('nonnegative rational string required')
 try:return F(x)
 except (ValueError,ZeroDivisionError):raise ValueError('invalid rational') from None
def measure(v):
 a=sorted(v);n=len(a);total=sum(a,F(0));cum=F(0);rows=[];area=F(0)
 for i,x in enumerate(a,1):
  previous=cum;cum+=x
  if total:area+=(previous+cum)/(2*n*total)
  rows.append(dict(rank=i,value=str(x),population_share=str(F(i,n)),cumulative_share=str(cum/total) if total else None))
 g=1-2*area if total else None
 return dict(count=n,total=str(total),mean=str(total/n),status='defined' if total else 'undefined_zero_total',gini=str(g) if g is not None else None,max_gini=str(F(n-1,n)),rows=rows)
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'values'} or not isinstance(o['values'],list) or not 1<=len(o['values'])<=64:raise ValueError('expected 1..64 values')
 return measure(list(map(literal,o['values'])))
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(raw)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
