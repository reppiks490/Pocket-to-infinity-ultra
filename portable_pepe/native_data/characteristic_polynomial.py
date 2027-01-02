"""Exact formal characteristic polynomial of a bounded rational matrix."""
from fractions import Fraction as F
import re
def rat(x):
 if type(x) is not str or not re.fullmatch(r"[+-]?[0-9]{1,9}(?:/[1-9][0-9]{0,8})?",x):raise ValueError("rational token")
 return F(x)
def evaluate(a):
 if type(a) is not dict or set(a)!={"matrix"}:raise ValueError("schema")
 A=a["matrix"]
 if type(A) is not list or not 1<=len(A)<=6:raise ValueError("bounded matrix")
 n=len(A)
 if any(type(r) is not list or len(r)!=n for r in A):raise ValueError("square matrix")
 A=[list(map(rat,r)) for r in A]
 B=[[F(i==j) for j in range(n)] for i in range(n)];c=[F(1)]
 for k in range(1,n+1):
  D=[[sum((A[i][h]*B[h][j] for h in range(n)),F(0)) for j in range(n)] for i in range(n)]
  v=-sum(D[i][i] for i in range(n))/k;c.append(v)
  B=[[D[i][j]+(v if i==j else 0) for j in range(n)] for i in range(n)]
 if any(v for r in B for v in r):raise ArithmeticError("Cayley-Hamilton residual")
 if any(v.numerator.bit_length()>4096 or v.denominator.bit_length()>4096 for v in c):raise ValueError("result bound")
 return dict(degree=n,coefficients_descending=list(map(str,c)),trace=str(-c[1]),determinant=str((-1)**n*c[-1]),cayley_hamilton_zero=True,scope="Exact formal characteristic polynomial of a rational square matrix; no numerical eigenvalue or predictive inference.")
