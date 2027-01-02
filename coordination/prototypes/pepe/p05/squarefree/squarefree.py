"""Exact square-free decomposition over rational formal polynomials."""
from fractions import Fraction as F
import re
def rat(s):
 if type(s) is not str or not re.fullmatch(r"[+-]?[0-9]{1,9}(?:/[1-9][0-9]{0,8})?",s):raise ValueError("rational token")
 return F(s)
def trim(p):
 p=p[:]
 while len(p)>1 and not p[-1]:p.pop()
 return p
def mono(p):
 p=trim(p)
 return p if p==[0] else [x/p[-1] for x in p]
def divmodp(a,b):
 a=trim(a);b=trim(b)
 if b==[0]:raise ValueError("zero divisor")
 q=[F(0)]*max(1,len(a)-len(b)+1)
 while a!=[0] and len(a)>=len(b):
  i=len(a)-len(b);v=a[-1]/b[-1];q[i]=v
  for j,x in enumerate(b):a[i+j]-=v*x
  a=trim(a)
 return trim(q),a
def exact(a,b):
 q,r=divmodp(a,b)
 if r!=[0]:raise ArithmeticError("nonexact division")
 return q
def gcd(a,b):
 while b!=[0]:_,r=divmodp(a,b);a,b=b,r
 return mono(a)
def evaluate(a):
 if type(a) is not dict or set(a)!={"coefficients_ascending"}:raise ValueError("schema")
 p=a["coefficients_ascending"]
 if type(p) is not list or not 1<=len(p)<=9:raise ValueError("degree bound")
 p=trim(list(map(rat,p)))
 if p==[0]:raise ValueError("zero polynomial")
 lead=p[-1];f=mono(p);factors=[]
 if len(f)>1:
  der=[i*f[i] for i in range(1,len(f))];c=gcd(f,der);w=exact(f,c);i=1
  while w!=[1]:
   y=gcd(w,c);z=exact(w,y)
   if z!=[1]:factors.append((i,z))
   w=y;c=exact(c,y);i+=1
   if i>len(f):raise ArithmeticError("multiplicity bound")
 if any(v.numerator.bit_length()>4096 or v.denominator.bit_length()>4096 for _,q in factors for v in q):raise ValueError("result bound")
 return dict(degree=len(p)-1,leading_coefficient=str(lead),factors=[dict(multiplicity=i,coefficients_ascending=list(map(str,q))) for i,q in factors],scope="Exact rational square-free decomposition by multiplicity, not irreducible factorization or numerical roots.")
