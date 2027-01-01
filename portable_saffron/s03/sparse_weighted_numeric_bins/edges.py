"""Exact equally spaced abstract bin edges with optional rounded display labels."""
import json,re,sys
from fractions import Fraction
def literal(s):
 if not isinstance(s,str) or len(s)>100 or not re.fullmatch(r"[+-]?[0-9]+(?:/[0-9]+|\.[0-9]+)?",s):raise ValueError("invalid literal rational")
 try:return Fraction(s)
 except (ValueError,ZeroDivisionError):raise ValueError("invalid rational") from None
def fixed(x,p):
 v=round(x*10**p);s=str(abs(v)).zfill(p+1)
 return ("-" if v<0 else "")+(s if p==0 else s[:-p]+"."+s[-p:])
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={"lower","upper","bins","places"}:raise ValueError("invalid schema")
 a,b=literal(o["lower"]),literal(o["upper"]);n,p=o["bins"],o["places"]
 if a>=b or type(n) is not int or not 1<=n<=64 or type(p) is not int or not 0<=p<=32:raise ValueError("invalid range, bins or precision")
 w=(b-a)/n;edges=[a+i*w for i in range(n+1)];display=[fixed(e,p) for e in edges]
 return {"edges":[str(e) for e in edges],"width":str(w),"display":display,"places":p,"rounding":"half_even","display_collisions":[i for i in range(1,len(display)) if display[i]==display[i-1]],"boundary":"left_closed_right_open_last_closed"}
if __name__=="__main__":
 try:
  b=sys.stdin.buffer.read(4097)
  if len(b)>4096:raise ValueError("input too long")
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print("invalid input:",e,file=sys.stderr);sys.exit(2)
