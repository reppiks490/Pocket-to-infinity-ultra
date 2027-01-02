"""Exact formal rational least-squares projection by unnormalized Gram-Schmidt."""
import re
from fractions import Fraction as F
def rat(x):
 if type(x) is not str or not re.fullmatch(r"[+-]?[0-9]{1,9}(?:/[1-9][0-9]{0,8})?",x):raise ValueError("rational token")
 return F(x)
def dot(a,b):return sum((x*y for x,y in zip(a,b)),F(0))
def evaluate(a):
 if type(a) is not dict or set(a)!={"matrix","target"}:raise ValueError("schema")
 A,b=a["matrix"],a["target"]
 if type(A) is not list or not 1<=len(A)<=8 or type(A[0]) is not list or not 1<=len(A[0])<=8:raise ValueError("bounded matrix")
 m,n=len(A),len(A[0])
 if any(type(r) is not list or len(r)!=n for r in A) or type(b) is not list or len(b)!=m:raise ValueError("shape")
 A=[list(map(rat,r)) for r in A];b=list(map(rat,b));U=[];C=[];piv=[]
 for j in range(n):
  u=[r[j] for r in A];c=[F(i==j) for i in range(n)]
  for v,d in zip(U,C):
   f=dot(u,v)/dot(v,v);u=[x-f*y for x,y in zip(u,v)];c=[x-f*y for x,y in zip(c,d)]
  if any(u):U.append(u);C.append(c);piv.append(j)
 x=[F(0)]*n
 for u,c in zip(U,C):
  k=dot(b,u)/dot(u,u);x=[y+k*z for y,z in zip(x,c)]
 fitted=[dot(row,x) for row in A];res=[v-y for v,y in zip(b,fitted)]
 orth=[dot([r[j] for r in A],res) for j in range(n)]
 assert not any(orth)
 if any(v.numerator.bit_length()>4096 or v.denominator.bit_length()>4096 for v in x+fitted+res+orth+[dot(res,res)]):raise ValueError("result bound")
 return dict(rows=m,columns=n,rank=len(U),pivot_columns=piv,status="unique" if len(U)==n else "nonunique",solution=list(map(str,x)),projection=list(map(str,fitted)),residual=list(map(str,res)),normal_residual=list(map(str,orth)),squared_error=str(dot(res,res)),scope="Formal abstract rational least-squares projection; nonunique coefficient vector uses first independent columns, no statistical or predictive meaning.")
