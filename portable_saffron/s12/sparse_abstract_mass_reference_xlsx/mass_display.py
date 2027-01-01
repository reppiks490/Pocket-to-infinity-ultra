"""Independent signed decimal display and explicit marginal reconciliation."""
import json,sys
from fractions import Fraction as F
from mass_reference import evaluate,load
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
def display(d):
    if not isinstance(d,dict) or set(d)!={"rows","columns","values","places","mode"}:raise ValueError("invalid input")
    p,m=d["places"],d["mode"];settings(p,m)
    r=evaluate({k:d[k] for k in ("rows","columns","values")})
    result=[]
    for v in r["cells"]:
        result.append({**v,"mass_display":cell(v["mass"],p,m),"reference_display":cell(v["reference"],p,m),"difference_display":cell(v["difference"],p,m)})
    def reconcile(axis,totals):
        out={}
        for k,v in totals.items():
            selected=[x for x in r["cells"] if x[axis]==k]
            u=units(F(v),p,m);a=sum(units(F(x["mass"]),p,m) for x in selected)
            b=sum(units(F(x["reference"]),p,m) for x in selected) if r["reference_defined"] else None
            out[k]={"exact_total":v,"rounded_total":fmt(u,p),"mass_display_sum":fmt(a,p),"mass_display_minus_rounded_total":str(F(a-u,10**p)),"reference_display_sum":fmt(b,p) if b is not None else None,"reference_display_minus_rounded_total":str(F(b-u,10**p)) if b is not None else None}
        return out
    return {**r,"places":p,"mode":m,"cells":result,"row_reconciliation":reconcile("row",r["row_totals"]),"column_reconciliation":reconcile("column",r["column_totals"]),"normalized_half_l1_display":cell(r["normalized_half_l1"],p,m)}
def main():
    try:print(json.dumps(display(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
