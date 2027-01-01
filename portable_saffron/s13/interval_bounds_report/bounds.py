"""Exact range of one declared elementary arithmetic operation on closed intervals."""
from fractions import Fraction
import json,sys,re
def literal(x):
 if not isinstance(x,str) or len(x)>100 or not re.fullmatch(r"[+-]?[0-9]+(?:/[0-9]+|\.[0-9]+)?",x):raise ValueError("bounded rational string required")
 try:return Fraction(x)
 except (ValueError,ZeroDivisionError):raise ValueError("invalid rational") from None
def interval(a):
 if not isinstance(a,list) or len(a)!=2:raise ValueError("two closed endpoints required")
 l,h=map(literal,a)
 if l>h:raise ValueError("reversed interval")
 return l,h
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={"op","left","right"}:raise ValueError("unexpected schema")
 op=o["op"];a,b=interval(o["left"]);c,d=interval(o["right"])
 if op not in ("add","subtract","multiply","divide"):raise ValueError("unsupported operation")
 result={"op":op,"left":[str(a),str(b)],"right":[str(c),str(d)],"assumption":"independent_set_membership"}
 if op=="divide" and c<=0<=d:return {**result,"status":"undefined_possible_zero","bounds":None,"width":None}
 if op=="add":values=(a+c,b+d)
 elif op=="subtract":values=(a-d,b-c)
 elif op=="multiply":values=(a*c,a*d,b*c,b*d)
 else:values=(a/c,a/d,b/c,b/d)
 lo,hi=min(values),max(values)
 return {**result,"status":"bounded","bounds":[str(lo),str(hi)],"width":str(hi-lo)}
if __name__=="__main__":
 try:
  b=sys.stdin.buffer.read(4097)
  if len(b)>4096:raise ValueError("input too long")
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print("invalid input:",e,file=sys.stderr);sys.exit(2)
