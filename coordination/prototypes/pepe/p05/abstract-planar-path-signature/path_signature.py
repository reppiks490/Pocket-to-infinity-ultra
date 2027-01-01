"""Exact first/second path signature for supplied abstract planar rational coordinates."""
import re
from fractions import Fraction as F
def q(v):
 if type(v) is not str or not re.fullmatch(r"[+-]?[0-9]{1,9}(?:/[1-9][0-9]{0,8})?",v):raise ValueError("rational token")
 return F(v)
def sig(points):
 L=[F(0),F(0)];S=[[F(0),F(0)],[F(0),F(0)]]
 for a,b in zip(points,points[1:]):
  d=[b[i]-a[i] for i in range(2)]
  for i in range(2):
   for j in range(2):S[i][j]+=L[i]*d[j]+d[i]*d[j]/2
  L=[L[i]+d[i] for i in range(2)]
 return L,S
def evaluate(a):
 if type(a) is not dict or set(a)!={"points"} or type(a["points"]) is not list or not 2<=len(a["points"])<=64:raise ValueError("bounded path")
 p=[]
 for row in a["points"]:
  if type(row) is not list or len(row)!=2:raise ValueError("planar pair")
  p.append(list(map(q,row)))
 L,S=sig(p)
 if any(x.numerator.bit_length()>3300 or x.denominator.bit_length()>3300 for x in L+[x for row in S for x in row]):raise ValueError("aggregate bound")
 assert all(S[i][j]+S[j][i]==L[i]*L[j] for i in range(2) for j in range(2))
 return {"level1":list(map(str,L)),"level2":[list(map(str,row)) for row in S],"signed_area":str((S[0][1]-S[1][0])/2),"scope":"abstract rational polygonal path; second-level truncation, no physical/time/prediction interpretation"}

if __name__=="__main__":
 import sys,json
 try:
  raw=sys.stdin.read(65537)
  if len(raw)>65536:raise ValueError("input bound")
  def unique(items):
   out={}
   for k,v in items:
    if k in out:raise ValueError("duplicate key")
    out[k]=v
   return out
  print(json.dumps(evaluate(json.loads(raw,object_pairs_hook=unique)),ensure_ascii=True,sort_keys=True,allow_nan=False))
 except (ValueError,TypeError,RecursionError,OverflowError):raise SystemExit(2)
