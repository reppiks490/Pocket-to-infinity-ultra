"""Exact forward differences on supplied abstract equally indexed values."""
from fractions import Fraction as F
import json,re,sys
def literal(x):
 if not isinstance(x,str) or len(x)>40 or not re.fullmatch(r'[+-]?[0-9]+(?:/[0-9]+|\.[0-9]+)?',x):raise ValueError('invalid exact literal')
 try:return F(x)
 except (ValueError,ZeroDivisionError):raise ValueError('invalid exact literal') from None
def table(v,order):
 out=[list(v)]
 for _ in range(order):
  d=out[-1];out.append([b-a for a,b in zip(d,d[1:])])
 return out
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'values','order'}:raise ValueError('invalid schema')
 v=o['values'];k=o['order']
 if not isinstance(v,list) or not 2<=len(v)<=64 or type(k) is not int or not 1<=k<=min(8,len(v)-1):raise ValueError('invalid value count/order')
 rows=table(list(map(literal,v)),k)
 return dict(declared=len(v),max_order=k,levels=[dict(order=j,values=list(map(str,row)),count=len(row),constant=all(x==row[0] for x in row)) for j,row in enumerate(rows)],total_cells=sum(map(len,rows)))
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
