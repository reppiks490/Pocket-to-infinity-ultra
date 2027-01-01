"""Exact, bounded-denominator approximation of ordinary rational data."""
import json,re,sys
from fractions import Fraction

def evaluate(obj):
    if not isinstance(obj,dict) or set(obj)!={"value","max_denominator"}:
        raise ValueError("expected value and max_denominator")
    raw=obj["value"]; bound=obj["max_denominator"]
    if type(bound) is not int or not 1<=bound<=4096:
        raise ValueError("max_denominator must be integer 1..4096")
    if not isinstance(raw,str) or len(raw)>100 or not re.fullmatch(r"[+-]?[0-9]+(?:/[0-9]+|\.[0-9]+)?",raw):
        raise ValueError("value must be a bounded literal rational")
    try: x=Fraction(raw)
    except (ZeroDivisionError,ValueError): raise ValueError("invalid rational") from None
    lower=None; upper=None
    for d in range(1,bound+1):
        p,remain=divmod(x.numerator*d,x.denominator)
        a=Fraction(p,d); b=Fraction(p+(remain!=0),d)
        lower=a if lower is None else max(a,lower)
        upper=b if upper is None else min(b,upper)
    nearest=min((lower,upper),key=lambda z:(abs(z-x),z.denominator,abs(z),z))
    return {"value":raw,"exact":str(x),"max_denominator":bound,"nearest":str(nearest),
            "lower":str(lower),"upper":str(upper),"error":str(nearest-x),
            "bracket_width":str(upper-lower),"exact_match":nearest==x,
            "tie":lower!=upper and x-lower==upper-x}
if __name__=="__main__":
    try:
        data=sys.stdin.buffer.read(2049)
        if len(data)>2048: raise ValueError("input too long")
        print(json.dumps(evaluate(json.loads(data)),sort_keys=True))
    except (ValueError,UnicodeError) as exc:
        print(f"invalid input: {exc}",file=sys.stderr);sys.exit(2)
