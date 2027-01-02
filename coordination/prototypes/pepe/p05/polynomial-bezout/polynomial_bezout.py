"""Exact Bezout witness for bounded formal rational polynomial pairs."""
from fractions import Fraction as F
import re
def ck(x):
 if max(x.numerator.bit_length(),x.denominator.bit_length())>2048:raise ValueError("arithmetic cap")
 return x
def trim(p):
 while len(p)>1 and p[-1]==0:p.pop()
 return p
def read(xs):
 if type(xs) is not list or not 1<=len(xs)<=9 or any(type(x) is not str or not re.fullmatch(r"[+-]?[0-9]{1,8}(?:/[1-9][0-9]{0,7})?",x) for x in xs):raise ValueError("rational polynomial")
 return trim(list(map(F,xs)))
def sub(a,b):
 return trim([ck((a[i] if i<len(a) else F(0))-(b[i] if i<len(b) else F(0))) for i in range(max(len(a),len(b)))])
def mul(a,b):
 c=[F(0)]*(len(a)+len(b)-1)
 for i,x in enumerate(a):
  for j,y in enumerate(b):c[i+j]=ck(c[i+j]+ck(x*y))
 return trim(c)
def divrem(a,b):
 if b==[0]:raise ValueError("zero divisor")
 a=a[:];q=[F(0)]*max(1,len(a)-len(b)+1)
 while a!=[0] and len(a)>=len(b):
  k=len(a)-len(b);v=ck(a[-1]/b[-1]);q[k]=v
  for j,x in enumerate(b):a[k+j]=ck(a[k+j]-ck(v*x))
  trim(a)
 return trim(q),a
def evaluate(a):
 if type(a) is not dict or set(a)!={"left_ascending","right_ascending"}:raise ValueError("schema")
 left,right=read(a["left_ascending"]),read(a["right_ascending"])
 if left==right==[0]:raise ValueError("both zero")
 x,y=left,right;u,v=[F(1)],[F(0)];w,z=[F(0)],[F(1)];steps=0
 while y!=[0]:
  q,r=divrem(x,y);x,y=y,r;u,w=w,sub(u,mul(q,w));v,z=z,sub(v,mul(q,z));steps+=1
  if steps>10:raise ArithmeticError("iteration cap")
 lead=x[-1];g,U,V=([ck(v/lead) for v in s] for s in (x,u,v))
 if sub(sub(g,mul(U,left)),mul(V,right))!=[0]:raise ArithmeticError("identity")
 l,lr=divrem(left,g);r,rr=divrem(right,g)
 if lr!=[0] or rr!=[0]:raise ArithmeticError("division")
 return dict(gcd_ascending=list(map(str,g)),left_witness_ascending=list(map(str,U)),right_witness_ascending=list(map(str,V)),left_quotient_ascending=list(map(str,l)),right_quotient_ascending=list(map(str,r)),degree=len(g)-1,scope="Exact abstract polynomial identity U*A+V*B=monic GCD; no numerical roots.")
