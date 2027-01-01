"""Exact display bounds for fractions of other abstract values strictly lower."""
import json,sys
from fractions import Fraction as F
from rank_bounds import calculate,load
def rounded(x,places,mode):
    n,d=x.numerator*10**places,x.denominator
    q,r=divmod(n,d)
    return q+int(2*r>d or (2*r==d and (mode=="half_up" or q%2)))
def fmt(n,p):
    s=str(n).zfill(p+1)
    return s if p==0 else s[:-p]+"."+s[-p:]
def display(data):
    if not isinstance(data,dict) or set(data)!={"items","places","mode"}: raise ValueError("items, places, mode required")
    p,m=data["places"],data["mode"]
    if type(p) is not int or not 0<=p<=32 or m not in ("half_even","half_up"):raise ValueError("invalid display policy")
    r=calculate({"items":data["items"]}); n=r["count"]-1
    for v in r["items"].values():
        if n==0:
            v["strict_lower_fraction"]=None
            continue
        a,b=F(v["rank_min"]-1,n),F(v["rank_max"]-1,n)
        scale=10**p
        x,y=rounded(a,p,m),rounded(b,p,m)
        v["strict_lower_fraction"]={"minimum":str(a),"maximum":str(b),"outward_minimum":fmt(a.numerator*scale//a.denominator,p),"outward_maximum":fmt(-(-b.numerator*scale//b.denominator),p),"certified_nearest":fmt(x,p) if x==y else None}
    return {**r,"places":p,"mode":m,"fraction_semantics":"fraction of other supplied items strictly lower; singleton undefined; not a population percentile"}
def main():
    try:print(json.dumps(display(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
