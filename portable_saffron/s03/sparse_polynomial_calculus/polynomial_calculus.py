"""Exact formal polynomial derivative and definite integral on abstract rational bounds."""
import json,re,sys
from fractions import Fraction as F
NUM=re.compile(r'[+-]?(?:[0-9]{1,12}(?:\.[0-9]{1,12})?|[0-9]{1,12}/[1-9][0-9]{0,11})\Z')
def parse(x):
    if not isinstance(x,str) or not NUM.fullmatch(x):raise ValueError("bounded rational required")
    return F(x)
def load(s):
    if len(s)>65536:raise ValueError("input size")
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError("duplicate key")
            d[k]=v
        return d
    def bad(_):raise ValueError("nonfinite")
    return json.loads(s,object_pairs_hook=pairs,parse_constant=bad)
def bounds(v):
    if not isinstance(v,list) or len(v)!=2:raise ValueError("two bounds required")
    return tuple(map(parse,v))
def coefficients(v):
    if not isinstance(v,list) or not 1<=len(v)<=32:raise ValueError("1–32 coefficients")
    return list(map(parse,v))
def horner(c,x):
    n=F(0)
    for a in reversed(c):n=n*x+a
    return n
def calculate(c,a,b):
    dc=[i*v for i,v in enumerate(c) if i] or [F(0)]
    pc=[F(0)]+[v/(i+1) for i,v in enumerate(c)]
    return dict(coefficients=list(map(str,c)),derivative=list(map(str,dc)),primitive_zero_constant=list(map(str,pc)),bounds=[str(a),str(b)],value_at_start=str(horner(c,a)),value_at_end=str(horner(c,b)),derivative_at_start=str(horner(dc,a)),derivative_at_end=str(horner(dc,b)),signed_integral=str(horner(pc,b)-horner(pc,a)),scope="Formal supplied polynomial, rational derivative and oriented signed integral; no physical/time or predictive interpretation.")
def evaluate(d):
    if not isinstance(d,dict) or set(d)!={"coefficients","bounds"}:raise ValueError("schema")
    return calculate(coefficients(d["coefficients"]),*bounds(d["bounds"]))
def main():
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
