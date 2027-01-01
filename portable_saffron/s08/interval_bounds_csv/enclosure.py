"""Exact outward decimal bounds and count of grid points inside a closed interval."""
from fractions import Fraction
import json,sys,re
def literal(x):
 if not isinstance(x,str) or len(x)>256 or not re.fullmatch(r"[+-]?[0-9]+(?:/[0-9]+|\.[0-9]+)?",x):raise ValueError("bad rational")
 try:return Fraction(x)
 except (ValueError,ZeroDivisionError):raise ValueError("bad rational") from None
def floor(x):return x.numerator//x.denominator
def ceil(x):return -floor(-x)
def fixed(n,p):
 s=str(abs(n)).zfill(p+1)
 return ("-" if n<0 else "")+(s if p==0 else s[:-p]+"."+s[-p:])
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={"bounds","places"} or not isinstance(o["bounds"],list) or len(o["bounds"])!=2:raise ValueError("invalid schema")
 a,b=map(literal,o["bounds"]);p=o["places"]
 if a>b or type(p) is not int or not 0<=p<=32:raise ValueError("invalid bounds or precision")
 m=10**p;l,u=floor(a*m),ceil(b*m);il,iu=ceil(a*m),floor(b*m)
 return {"bounds":[str(a),str(b)],"places":p,"outer":[fixed(l,p),fixed(u,p)],
         "inner":[fixed(il,p),fixed(iu,p)] if il<=iu else None,"grid_points":max(0,iu-il+1),
         "lower_expansion":str(a-Fraction(l,m)),"upper_expansion":str(Fraction(u,m)-b)}
if __name__=="__main__":
 try:
  b=sys.stdin.buffer.read(4097)
  if len(b)>4096:raise ValueError("input too long")
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print("invalid input:",e,file=sys.stderr);sys.exit(2)
