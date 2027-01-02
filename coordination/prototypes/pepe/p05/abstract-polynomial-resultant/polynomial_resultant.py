"""Exact abstract polynomial resultant via a bounded Sylvester determinant."""
import re
from fractions import Fraction as F
def poly(v):
 if type(v) is not list or not 1<=len(v)<=9:raise ValueError("bounded coefficient list")
 if any(type(x) is not str or not re.fullmatch(r"[+-]?[0-9]{1,9}(?:/[1-9][0-9]{0,8})?",x) for x in v):raise ValueError("rational token")
 a=list(map(F,v))
 if not a[-1]:raise ValueError("zero polynomial or noncanonical trailing zero")
 return a
def det(M):
 n=len(M);a=[r[:] for r in M];d=F(1)
 for i in range(n):
  j=next((k for k in range(i,n) if a[k][i]),None)
  if j is None:return F(0)
  if j!=i:a[i],a[j]=a[j],a[i];d=-d
  p=a[i][i];d*=p
  for k in range(i+1,n):
   f=a[k][i]/p
   for l in range(i+1,n):a[k][l]-=f*a[i][l]
   a[k][i]=F(0)
 return d
def evaluate(a):
 if type(a) is not dict or set(a)!={"left","right"}:raise ValueError("schema")
 p=poly(a["left"]);q=poly(a["right"]);m=len(p)-1;n=len(q)-1
 M=[]
 for i in range(n):M.append([F(0)]*i+p[::-1]+[F(0)]*(n-i-1))
 for i in range(m):M.append([F(0)]*i+q[::-1]+[F(0)]*(m-i-1))
 r=det(M)
 if r.numerator.bit_length()>4096 or r.denominator.bit_length()>4096:raise ValueError("aggregate bound")
 return dict(left_degree=m,right_degree=n,resultant=str(r),common_root_over_algebraic_closure=(r==0),scope="Exact formal rational polynomial resultant, low-to-high coefficients, nonzero polynomials only; no physical or predictive interpretation.")
if __name__=="__main__":
 import sys,json
 try:
  raw=sys.stdin.read(65537)
  if len(raw)>65536:raise ValueError("input size")
  def unique(pairs):
   d={}
   for k,v in pairs:
    if k in d:raise ValueError("duplicate")
    d[k]=v
   return d
  print(json.dumps(evaluate(json.loads(raw,object_pairs_hook=unique)),sort_keys=True))
 except (ValueError,TypeError,RecursionError,OverflowError):raise SystemExit(2)
