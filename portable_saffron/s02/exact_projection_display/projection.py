"""Exact abstract rational vector projection and orthogonal residual."""
from fractions import Fraction as F
import json,re,sys
def literal(x):
 if not isinstance(x,str) or len(x)>24 or not re.fullmatch(r'[+-]?[0-9]+(?:/[0-9]+|\.[0-9]+)?',x):raise ValueError('invalid rational literal')
 try:return F(x)
 except (ValueError,ZeroDivisionError):raise ValueError('invalid rational') from None
def dot(a,b):return sum((x*y for x,y in zip(a,b)),F(0))
def decompose(v,a):
 q=dot(a,a);n=dot(v,v);d=dot(v,a)
 if q==0:return dict(status='undefined_zero_axis',axis_norm_squared='0',vector_norm_squared=str(n),dot=str(d),coefficient=None,projection=None,residual=None,projection_norm_squared=None,residual_norm_squared=None,orthogonality_dot=None,cosine_squared=None,dot_sign=0)
 k=d/q;p=[k*x for x in a];r=[x-y for x,y in zip(v,p)]
 return dict(status='defined',axis_norm_squared=str(q),vector_norm_squared=str(n),dot=str(d),coefficient=str(k),projection=list(map(str,p)),residual=list(map(str,r)),projection_norm_squared=str(dot(p,p)),residual_norm_squared=str(dot(r,r)),orthogonality_dot=str(dot(r,a)),cosine_squared=str(d*d/(n*q)) if n else None,dot_sign=(d>0)-(d<0))
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'vector','axis'}:raise ValueError('invalid schema')
 v,a=o['vector'],o['axis']
 if not isinstance(v,list) or not isinstance(a,list) or len(v)!=len(a) or not 1<=len(v)<=32:raise ValueError('equal nonempty vectors of 1..32 coordinates required')
 v=list(map(literal,v));a=list(map(literal,a))
 return dict(vector=list(map(str,v)),axis=list(map(str,a)),dimensions=len(v),**decompose(v,a))
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too long')
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
