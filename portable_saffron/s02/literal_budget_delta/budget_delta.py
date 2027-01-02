"""Signed literal count differences, display rounding is not admission."""
from fractions import Fraction
import json,sys
from budget_reconcile import reconcile,parse
def display(n,d,places,mode):
    if d==0:return None
    f=Fraction(n*100,d)
    s=10**places;q,r=divmod(abs(f.numerator)*s,f.denominator)
    if r*2>f.denominator or (r*2==f.denominator and (mode=='half-up' or q%2)):q+=1
    v=f'{q//s}.{q%s:0{places}d}' if places else str(q)
    return dict(exact=str(f),display=('-' if f<0 and q else '')+v,rounded_zero=q==0,actual_zero=n==0)
def report(d):
    if type(d) is not dict or set(d)!={'input','places','mode'}:raise ValueError('schema')
    p,m=d['places'],d['mode']
    if type(p) is not int or not 0<=p<=40 or m not in ('half-even','half-up'):raise ValueError('display')
    a=reconcile(d['input']);deltas=[];known=claimed=0;count=0
    for r in a['receipts']:
        v=r['observed']['literal_units'];u=r['computed_literal_units']
        if u is None:dx=None;ratio=None
        else:dx=v-u;ratio=display(dx,u,p,m);known+=u;claimed+=v;count+=1
        deltas.append(dict(part=r['observed']['part'],computed=u,claimed=v,delta=dx,relative_percent=ratio))
    return dict(reconciliation=a,places=p,mode=m,deltas=deltas,known_receipts=count,known_computed_units=known,known_claimed_units=claimed,known_delta=claimed-known if count else None,known_relative_percent=display(claimed-known,known,p,m) if count else None,scope='Claimed minus computed. Relative percent unavailable at computed zero; aggregate over computable receipt occurrences only, not unique source rows. Exact mismatch remains even if rounded zero; opposing deltas can cancel.')
if __name__=='__main__':
    try:print(json.dumps(report(parse(sys.stdin.read(262145))),indent=2,sort_keys=True))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
