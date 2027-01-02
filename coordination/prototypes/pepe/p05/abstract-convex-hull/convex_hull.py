"""Exact bounded convex hull of supplied abstract rational planar points."""
import re
from fractions import Fraction as F

def cross(a,b,c):
 return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def evaluate(a):
 if type(a) is not dict or set(a)!={"points"}:raise ValueError("schema")
 v=a["points"]
 if type(v) is not list or not 1<=len(v)<=64:raise ValueError("bounded point list")
 if any(type(p) is not list or len(p)!=2 or any(type(x) is not str or not re.fullmatch(r"[+-]?[0-9]{1,9}(?:/[1-9][0-9]{0,8})?",x) for x in p) for p in v):raise ValueError("bounded rational coordinates")
 pts=sorted(set(tuple(map(F,p)) for p in v))
 def chain(seq):
  h=[]
  for p in seq:
   while len(h)>=2 and cross(h[-2],h[-1],p)<=0:h.pop()
   h.append(p)
  return h
 if len(pts)==1:h=pts
 else:h=chain(pts)[:-1]+chain(reversed(pts))[:-1]
 twice=sum((a[0]*b[1]-a[1]*b[0] for a,b in zip(h,h[1:]+h[:1])),F(0))
 assert twice>=0
 if len(h)>2:assert all(cross(a,b,p)>=0 for a,b in zip(h,h[1:]+h[:1]) for p in pts)
 if twice.numerator.bit_length()>4096 or twice.denominator.bit_length()>4096:raise ValueError("exact result bound")
 return dict(input_points=len(v),unique_points=len(pts),vertices=[list(map(str,p)) for p in h],dimension=0 if len(h)==1 else 1 if not twice else 2,area=str(twice/2),scope="Formal planar rational points only; extreme vertices CCW from lexicographic minimum, collinear edge interior points excluded. No physical or predictive interpretation.")
