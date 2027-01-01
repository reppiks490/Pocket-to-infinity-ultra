"""Exact abstract 2-D affine coordinates for ordinary layout/math."""
from fractions import Fraction as F
import json,re,sys
def rational(x,limit=100):
 if not isinstance(x,str) or len(x)>limit or not re.fullmatch(r'[+-]?[0-9]+(?:/[0-9]+|\.[0-9]+)?',x):raise ValueError('invalid rational literal')
 try:return F(x)
 except (ValueError,ZeroDivisionError):raise ValueError('invalid rational') from None
def matrix(x,limit=100):
 if not isinstance(x,list) or len(x)!=2 or any(not isinstance(r,list) or len(r)!=3 for r in x):raise ValueError('two rows of three required')
 return [[rational(v,limit) for v in r] for r in x]
def point(x):
 if not isinstance(x,list) or len(x)!=2:raise ValueError('two coordinates required')
 return list(map(rational,x))
def apply(m,p):
 return [sum((m[i][j]*p[j] for j in range(2)),m[i][2]) for i in range(2)]
def determinant(m):return m[0][0]*m[1][1]-m[0][1]*m[1][0]
def inverse(m):
 d=determinant(m)
 if not d:return None
 a,b,t=m[0];c,e,u=m[1]
 return [[e/d,-b/d,(b*u-e*t)/d],[-c/d,a/d,(c*t-a*u)/d]]
def strs(m):return [list(map(str,r)) for r in m]
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'matrix','points'}:raise ValueError('invalid schema')
 m=matrix(o['matrix']);p=o['points']
 if not isinstance(p,list) or not 1<=len(p)<=64:raise ValueError('1..64 points required')
 p=list(map(point,p));v=[apply(m,x) for x in p];d=determinant(m);inv=inverse(m)
 return dict(matrix=strs(m),points=strs(p),transformed=strs(v),determinant=str(d),orientation='preserved' if d>0 else 'reversed' if d<0 else 'collapsed',inverse=strs(inv) if inv is not None else None)
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
