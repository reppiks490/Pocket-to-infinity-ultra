"""Exact signed decimal display and segment-area reconciliation."""
import json,sys
from fractions import Fraction as F
from curve_difference import evaluate,load
def settings(p,m):
    if type(p)is not int or not 0<=p<=18 or m not in ("half_even","half_up"):raise ValueError("invalid display policy")
def units(x,p,m):
    q,r=divmod(abs(x.numerator)*10**p,x.denominator);q+=int(2*r>x.denominator or (2*r==x.denominator and (m=="half_up" or q%2)))
    return -q if x<0 else q
def fmt(n,p):
    s=str(abs(n)).zfill(p+1)
    return ("-" if n<0 else "")+(s if p==0 else s[:-p]+"."+s[-p:])
def cell(v,p,m):
    if v is None:return None
    x=F(v);u=units(x,p,m)
    return {"display":fmt(u,p),"display_minus_exact":str(F(u,10**p)-x)}
AREA=("signed_area","absolute_area")
def present(r,p,m):
    settings(p,m)
    metrics={k:cell(r[k],p,m) for k in ("compared_length","signed_area","absolute_area","mean_absolute_difference")}
    per=[{**x,"display":{k:cell(x[k],p,m) for k in ("start","end","difference_start","difference_end","signed_area","absolute_area","interior_crossing")}} for x in r["segments"]]
    reconciliation={}
    for k in AREA:
        if r[k] is None:reconciliation[k]=None
        else:
            t=units(F(r[k]),p,m);s=sum(units(F(x[k]),p,m) for x in r["segments"])
            reconciliation[k]={"independent_display_sum":fmt(s,p),"rounded_exact_total":fmt(t,p),"display_sum_minus_rounded_total":str(F(s-t,10**p))}
    return {**r,"places":p,"mode":m,"metrics":metrics,"segments":per,"area_reconciliation":reconciliation}
def display(d):
    if not isinstance(d,dict) or set(d)!={"left","right","places","mode"}:raise ValueError("invalid input")
    p,m=d["places"],d["mode"];r=evaluate({"left":d["left"],"right":d["right"]})
    out=present(r,p,m);out["point_display"]={k:cell(v,p,m) for k,v in r["point"].items()} if r["point"] else None
    return out
def main():
    try:print(json.dumps(display(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
