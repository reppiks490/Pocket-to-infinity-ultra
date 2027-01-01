"""Exact equality preimages of a supplied abstract piecewise linear function."""
from fractions import Fraction as F
import json,re,sys
def literal(x):
 if not isinstance(x,str) or len(x)>24 or not re.fullmatch(r'[+-]?[0-9]+(?:/[0-9]+|\.[0-9]+)?',x):raise ValueError('invalid exact literal')
 try:return F(x)
 except (ValueError,ZeroDivisionError):raise ValueError('invalid rational') from None
def solve(xs,ys,target):
 # Each known vertex is admissible, and each adjacent valid edge contributes its closed equality preimage.
 parts=[(x,x) for x,y in zip(xs,ys) if y==target]
 edges=[]
 for i,(a,b) in enumerate(zip(ys,ys[1:])):
  x,z=xs[i:i+2];lo=hi=None
  if a is None or b is None:status='unknown'
  elif a==b==target:status='plateau';lo,hi=x,z
  elif a!=b and min(a,b)<=target<=max(a,b):status='point';lo=hi=x+(z-x)*(target-a)/(b-a)
  else:status='no_match'
  if lo is not None:parts.append((lo,hi))
  edges.append(dict(edge=i+1,start=str(x),end=str(z),status=status,lower=str(lo) if lo is not None else None,upper=str(hi) if hi is not None else None))
 merged=[]
 for lo,hi in sorted(parts):
  if merged and lo<=merged[-1][1]:merged[-1]=(merged[-1][0],max(hi,merged[-1][1]))
  else:merged.append((lo,hi))
 return dict(components=[dict(lower=str(a),upper=str(b),kind='point' if a==b else 'interval') for a,b in merged],component_count=len(merged),total_interval_width=str(sum((b-a for a,b in merged),F(0))),edges=edges)
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'points','target'} or not isinstance(o['points'],list) or not 1<=len(o['points'])<=64:raise ValueError('expected 1..64 points')
 xs=[];ys=[]
 for row in o['points']:
  if not isinstance(row,dict) or set(row)!={'x','y'}:raise ValueError('invalid row')
  x,y=literal(row['x']),literal(row['y'])
  if xs and x<=xs[-1]:raise ValueError('strict increasing x required')
  xs.append(x);ys.append(y)
 t=literal(o['target'])
 return dict(points=[dict(x=str(x),y=str(y)) for x,y in zip(xs,ys)],target=str(t),**solve(xs,ys,t))
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(raw)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
