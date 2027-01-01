"""Certified display of marginal nonnegative mass ranges without narrowing."""
import json,sys
from fractions import Fraction as F
from rebin_bounds import evaluate,load
def settings(p,m):
    if type(p)is not int or not 0<=p<=18 or m not in ("half_even","half_up"):raise ValueError("display policy")
def nearest(x,p,m):
    q,r=divmod(x.numerator*10**p,x.denominator);return q+int(2*r>x.denominator or 2*r==x.denominator and (m=="half_up" or q%2))
def fmt(n,p):
    s=str(n).zfill(p+1);return s if p==0 else s[:-p]+"."+s[-p:]
def interval(lo,hi,p,m):
    settings(p,m);a=F(lo);scale=10**p;l=a*scale;floor=l.numerator//l.denominator
    h=F(hi) if hi is not None else None;ceil=None if h is None else -((-h*scale).numerator//(-h*scale).denominator)
    certified=fmt(nearest(a,p,m),p) if h is not None and nearest(a,p,m)==nearest(h,p,m) else None
    return dict(outward_lower=fmt(floor,p),outward_upper=fmt(ceil,p) if ceil is not None else None,lower_display_minus_exact=str(F(floor,scale)-a),upper_display_minus_exact=str(F(ceil,scale)-h) if h is not None else None,certified_nearest=certified)
def project(r,p,m):
    settings(p,m)
    return {**r,"places":p,"mode":m,"target_bins":[{**x,"display":interval(x["lower"],x["upper"],p,m)} for x in r["target_bins"]]}
def display(d):
    if not isinstance(d,dict) or set(d)!={"source_edges","target_edges","mass","places","mode"}:raise ValueError("schema")
    return project(evaluate({k:d[k] for k in ("source_edges","target_edges","mass")}),d["places"],d["mode"])
def main():
    try:print(json.dumps(display(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
