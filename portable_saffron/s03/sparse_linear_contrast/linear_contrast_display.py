"""Signed exact contrast display and additive audit."""
import sys,json
from fractions import Fraction as F
from linear_contrast import evaluate,load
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
def reconcile(terms,p,m,total):
    if total is None or any(v is None for v in terms):return None
    a=sum(units(F(v),p,m) for v in terms);b=units(F(total),p,m)
    return dict(independent_sum_display=fmt(a,p),rounded_exact_display=fmt(b,p),display_sum_minus_rounded_exact=str(F(a-b,10**p)))
def project(r,p,m):
    settings(p,m);rows=[]
    for c in r['contrasts']:
        keys=('total','positive','negative','absolute','weight_sum','cancellation_fraction')
        y={**c,'display':{k:cell(c.get(k),p,m) for k in keys},'contribution_display':[cell(v,p,m) for v in c['contributions']],'reconciliation':reconcile(c['contributions'],p,m,c['total'])}
        if 'known_total' in c:y.update(known_total_display=cell(c['known_total'],p,m),known_reconciliation=reconcile([v for v in c['contributions'] if v is not None],p,m,c['known_total']))
        rows.append(y)
    return {**r,'places':p,'mode':m,'contrasts':rows}
def display(d):
    if not isinstance(d,dict) or set(d)!={'rows','contrasts','places','mode'}:raise ValueError('schema')
    p,m=d['places'],d['mode'];settings(p,m)
    return project(evaluate({k:v for k,v in d.items() if k not in ('places','mode')}),p,m)
if __name__=='__main__':
    try:print(json.dumps(display(load(sys.stdin.read(65537))),indent=2,sort_keys=True))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
