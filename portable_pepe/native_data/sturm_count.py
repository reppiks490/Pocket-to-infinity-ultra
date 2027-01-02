"""Exact distinct real-root count of abstract rational polynomial on non-root endpoints."""
from fractions import Fraction as F
import re
def rational(v):
 if type(v) is not str or not re.fullmatch(r"[+-]?[0-9]{1,9}(?:/[1-9][0-9]{0,8})?",v):raise ValueError("bounded rational token")
 return F(v)
def trim(p):
 while p and not p[-1]:p.pop()
 return p
def rem(a,b):
 a=a[:]
 while len(a)>=len(b) and a:
  k=len(a)-len(b);c=a[-1]/b[-1]
  for i,x in enumerate(b):a[i+k]-=c*x
  trim(a)
 return a
def val(p,x):
 r=F(0)
 for c in reversed(p):r=r*x+c
 return r
def signs(seq,x):return [(v>0)-(v<0) for v in (val(p,x) for p in seq)]
def variations(s):
 q=[v for v in s if v];return sum(a!=b for a,b in zip(q,q[1:]))
def evaluate(a):
 if type(a) is not dict or set(a)!={"coefficients","lo","hi"}:raise ValueError("schema")
 c=a["coefficients"]
 if type(c) is not list or not 1<=len(c)<=9:raise ValueError("bounded degree")
 p=list(map(rational,c));lo,hi=rational(a["lo"]),rational(a["hi"])
 if not p[-1] or lo>=hi or not val(p,lo) or not val(p,hi):raise ValueError("nonzero canonical polynomial and non-root ordered endpoints")
 seq=[p]
 if len(p)>1:seq.append([i*p[i] for i in range(1,len(p))])
 while len(seq)>1:
  r=[-x for x in rem(seq[-2],seq[-1])]
  if not r:break
  if any(x.numerator.bit_length()>4096 or x.denominator.bit_length()>4096 for x in r):raise ValueError("chain bound")
  seq.append(r)
 l,h=signs(seq,lo),signs(seq,hi);vl,vh=variations(l),variations(h)
 assert 0<=vl-vh<=len(p)-1
 return dict(degree=len(p)-1,distinct_real_roots=vl-vh,lo_signs=l,hi_signs=h,lo_variations=vl,hi_variations=vh,chain_degrees=[len(q)-1 for q in seq],scope="Formal rational polynomial; distinct real roots strictly between supplied non-root endpoints. No physical, predictive or financial interpretation.")
