"""Smallest denominator satisfying a literal exact absolute error tolerance."""
from fractions import Fraction
import json,re,sys

def literal(x):
    if not isinstance(x,str) or len(x)>100 or not re.fullmatch(r"[+-]?[0-9]+(?:/[0-9]+|\.[0-9]+)?",x): raise ValueError("bad rational literal")
    try:return Fraction(x)
    except (ValueError,ZeroDivisionError):raise ValueError("bad rational literal") from None

def evaluate(obj):
    if not isinstance(obj,dict) or set(obj)!={"value","tolerance","max_denominator"}:raise ValueError("invalid schema")
    x=literal(obj["value"]); t=literal(obj["tolerance"]); m=obj["max_denominator"]
    if t<0 or type(m) is not int or not 1<=m<=4096:raise ValueError("invalid tolerance or bound")
    z=None
    for d in range(1,m+1):
        p,r=divmod(x.numerator*d,x.denominator)
        v=min((Fraction(p,d),Fraction(p+(r!=0),d)),key=lambda c:(abs(c-x),abs(c),c))
        if abs(v-x)<=t:
            z=v;break
    return {"value":obj["value"],"exact":str(x),"tolerance":str(t),"max_denominator":m,
            "status":"feasible" if z is not None else "infeasible","candidate":str(z) if z is not None else None,
            "denominator":z.denominator if z is not None else None,"error":str(z-x) if z is not None else None}
if __name__=="__main__":
    try:
        b=sys.stdin.buffer.read(2049)
        if len(b)>2048:raise ValueError("input too long")
        print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
    except (ValueError,UnicodeError) as e:
        print("invalid input:",e,file=sys.stderr);sys.exit(2)
