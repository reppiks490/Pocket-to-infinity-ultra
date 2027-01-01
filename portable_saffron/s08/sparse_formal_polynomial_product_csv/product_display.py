"""Exact independent decimal display of formal polynomial product coefficients."""
import json,sys
from fractions import Fraction as F
from polynomial_product import evaluate,load
def settings(p,m):
    if type(p)is not int or not 0<=p<=18 or m not in ("half_even","half_up"):raise ValueError("invalid display policy")
def units(x,p,m):
    n,d=abs(x.numerator)*10**p,x.denominator
    q,r=divmod(n,d)
    q+=int(2*r>d or (2*r==d and (m=="half_up" or q%2)))
    return -q if x<0 else q
def fmt(n,p):
    s=str(abs(n)).zfill(p+1)
    return ("-" if n<0 else "")+(s if p==0 else s[:-p]+"."+s[-p:])
def cell(x,p,m):
    u=units(x,p,m)
    return {"exact":str(x),"display":fmt(u,p),"display_minus_exact":str(F(u,10**p)-x)}
def display(d):
    if not isinstance(d,dict) or set(d)!={"left","right","places","mode"}:raise ValueError("left/right/places/mode required")
    p,m=d["places"],d["mode"];settings(p,m)
    r=evaluate({"left":d["left"],"right":d["right"]})
    a=list(map(F,r["coefficients"]));s=sum(a);sum_u=sum(units(x,p,m) for x in a)
    total_u=units(s,p,m)
    return {**r,"places":p,"mode":m,"display_coefficients":[cell(x,p,m) for x in a],"independent_display_sum":fmt(sum_u,p),"rounded_exact_total":fmt(total_u,p),"display_sum_minus_rounded_total":str(F(sum_u-total_u,10**p)),"display_sum_minus_exact_total":str(F(sum_u,10**p)-s)}
def main():
    try:print(json.dumps(display(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
