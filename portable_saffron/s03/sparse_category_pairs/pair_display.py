"""Independent exact decimal percentage displays; do not force apparent totals."""
import json,sys
from fractions import Fraction as F
from category_pairs import evaluate as exact,load
METRICS=('same_with_replacement','different_with_replacement','same_without_replacement','different_without_replacement')
FIELDS=('share','same_with','same_without')
def round_pct(s,p,mode):
    if s is None:return None
    n=F(s)*100*10**p;a,b=divmod(n.numerator,n.denominator)
    if b*2>n.denominator or b*2==n.denominator and (mode=='half_up' or a%2):a+=1
    digits=str(a).zfill(p+1)
    return digits[:-p]+'.'+digits[-p:] if p else digits
def evaluate(d):
    if type(d) is not dict or set(d)!={'categories','places','mode'} or type(d['places']) is not int or not 0<=d['places']<=40 or d['mode'] not in ('half_even','half_up'):raise ValueError('schema')
    p,m=d['places'],d['mode'];r=exact({'categories':d['categories']})
    def rounded(v):return round_pct(v,p,m)
    def drift(vals,target):
        if target is None or any(v is None for v in vals):return None
        return str(sum(map(F,vals),F(0))-F(target))
    aggregate={k:rounded(r[k]) for k in METRICS};rows=[dict(x,**{k+'_pct':rounded(x[k]) for k in FIELDS}) for x in r['rows']]
    reconciliation=dict(share_sum_drift=drift([x['share_pct'] for x in rows],'100' if r['total'] else None),
      same_with_contribution_drift=drift([x['same_with_pct'] for x in rows],aggregate[METRICS[0]]),
      same_without_contribution_drift=drift([x['same_without_pct'] for x in rows],aggregate[METRICS[2]]),
      with_complement_drift=drift([aggregate[METRICS[0]],aggregate[METRICS[1]]],'100'),
      without_complement_drift=drift([aggregate[METRICS[2]],aggregate[METRICS[3]]],'100'))
    return dict(r,rows=rows,places=p,mode=m,percentage_display=aggregate,reconciliation=reconciliation,display_scope='Independent rounded percent strings; drift in percentage points versus rounded aggregate or 100, not adjusted. Undefined remains null.')
if __name__=='__main__':
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
