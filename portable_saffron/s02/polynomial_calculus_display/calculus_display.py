"""Signed exact decimal presentation and additive integral contribution audit."""
import sys,json
from fractions import Fraction as F
from polynomial_calculus import evaluate,load
def settings(p,m):
    if type(p)is not int or not 0<=p<=18 or m not in ("half_even","half_up"):raise ValueError("display policy")
def units(x,p,m):
    q,r=divmod(abs(x.numerator)*10**p,x.denominator);q+=int(2*r>x.denominator or 2*r==x.denominator and (m=="half_up" or q%2))
    return -q if x<0 else q
def fmt(n,p):
    s=str(abs(n)).zfill(p+1);return ("-" if n<0 else "")+(s if p==0 else s[:-p]+"."+s[-p:])
def cell(v,p,m):
    if v is None:return None
    x=F(v);q=units(x,p,m)
    return {"display":fmt(q,p),"display_minus_exact":str(F(q,10**p)-x)}
SCALARS=("value_at_start","value_at_end","derivative_at_start","derivative_at_end","signed_integral")
ARRAYS=("coefficients","derivative","primitive_zero_constant")
def project(r,p,m):
    settings(p,m)
    return {**r,"places":p,"mode":m,"metrics":{k:cell(r[k],p,m) for k in SCALARS},"coefficient_display":{k:[cell(v,p,m) for v in r[k]] for k in ARRAYS}}
def reconcile(terms,p,m,total):
    if total is None:return None
    a=sum(units(F(v),p,m) for v in terms if v is not None);b=units(F(total),p,m)
    return dict(independent_sum_display=fmt(a,p),rounded_exact_display=fmt(b,p),display_sum_minus_rounded_exact=str(F(a-b,10**p)))
def display(d):
    if not isinstance(d,dict) or set(d)!={"coefficients","bounds","places","mode"}:raise ValueError("schema")
    p,m=d["places"],d["mode"];settings(p,m);r=evaluate({k:d[k] for k in ("coefficients","bounds")})
    a,b=map(F,r["bounds"]);terms=[str(F(v)*(b**(i+1)-a**(i+1))/(i+1)) for i,v in enumerate(r["coefficients"])]
    out=project(r,p,m);out["integral_terms"]=[{"degree":i,"exact":v,"display":cell(v,p,m)} for i,v in enumerate(terms)];out["integral_reconciliation"]=reconcile(terms,p,m,r["signed_integral"])
    return out
def main():
    try:print(json.dumps(display(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
