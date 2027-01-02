"""Exact inertia of a bounded formal symmetric rational matrix via congruence pivots."""
from fractions import Fraction as F
import re
def rat(x):
 if type(x) is not str or not re.fullmatch(r"[+-]?[0-9]{1,9}(?:/[1-9][0-9]{0,8})?",x):raise ValueError("rational token")
 return F(x)
def evaluate(a):
 if type(a) is not dict or set(a)!={"matrix"}:raise ValueError("schema")
 v=a["matrix"]
 if type(v) is not list or not 1<=len(v)<=8 or any(type(r) is not list or len(r)!=len(v) for r in v):raise ValueError("bounded square")
 M=[list(map(rat,r)) for r in v];n=len(M)
 if any(M[i][j]!=M[j][i] for i in range(n) for j in range(n)):raise ValueError("symmetric required")
 indices=list(range(n));p=q=z=0;pivots=[]
 def reorder(order):
  nonlocal M,indices
  M=[[M[i][j] for j in order] for i in order];indices=[indices[i] for i in order]
 while M:
  m=len(M)
  if any(x.numerator.bit_length()>4096 or x.denominator.bit_length()>4096 for row in M for x in row):raise ValueError("intermediate bound")
  k=next((i for i in range(m) if M[i][i]),None)
  if k is not None:
   reorder([k]+[i for i in range(m) if i!=k]);d=M[0][0];p+=d>0;q+=d<0
   pivots.append(dict(kind="scalar",indices=indices[:1],value=str(d)))
   M=[[M[i][j]-M[i][0]*M[0][j]/d for j in range(1,m)] for i in range(1,m)];indices=indices[1:];continue
  ij=next(((i,j) for i in range(m) for j in range(i+1,m) if M[i][j]),None)
  if ij is None:
   z+=m;pivots.append(dict(kind="zero",indices=indices[:],value="0"));break
  i,j=ij;reorder([i,j]+[k for k in range(m) if k not in ij]);b=M[0][1]
  assert M[0][0]==M[1][1]==0 and b
  p+=1;q+=1;pivots.append(dict(kind="offdiagonal_pair",indices=indices[:2],value=str(b)))
  M=[[M[i][j]-(M[i][0]*M[1][j]+M[i][1]*M[0][j])/b for j in range(2,m)] for i in range(2,m)];indices=indices[2:]
 assert p+q+z==n
 return dict(dimension=n,positive=p,negative=q,zero=z,rank=p+q,pivots=pivots,scope="Formal symmetric rational matrix inertia under exact congruence; no physical, financial or predictive meaning.")
