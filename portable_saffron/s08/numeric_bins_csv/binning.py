"""Exact numeric bin membership for supplied abstract rational edges."""
from fractions import Fraction
from bisect import bisect_right
import json,re,sys
def literal(s,limit=256):
 if not isinstance(s,str) or len(s)>limit or not re.fullmatch(r"[+-]?[0-9]+(?:/[0-9]+|\.[0-9]+)?",s):raise ValueError("invalid rational literal")
 try:return Fraction(s)
 except (ValueError,ZeroDivisionError):raise ValueError("invalid rational") from None
def edges(raw):
 if not isinstance(raw,list) or not 2<=len(raw)<=65:raise ValueError("2..65 edges required")
 e=[literal(s) for s in raw]
 if any(a>=b for a,b in zip(e,e[1:])):raise ValueError("edges must strictly increase")
 return e
def locate(e,x):
 if x<e[0]:return "below"
 if x>e[-1]:return "above"
 return min(len(e)-2,bisect_right(e,x)-1)
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={"edges","values"}:raise ValueError("invalid schema")
 e=edges(o["edges"]);v=o["values"]
 if not isinstance(v,list) or not 1<=len(v)<=64:raise ValueError("1..64 values required")
 x=[literal(s,100) for s in v];a=[locate(e,s) for s in x];c=[0]*(len(e)-1)
 for k in a:
  if type(k) is int:c[k]+=1
 return {"edges":[str(s) for s in e],"values":[str(s) for s in x],"assignments":a,"counts":c,"below":a.count("below"),"above":a.count("above"),"in_range":sum(c),"declared":len(v),"boundary":"left_closed_right_open_last_closed"}
if __name__=="__main__":
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError("input too long")
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print("invalid input:",e,file=sys.stderr);sys.exit(2)
