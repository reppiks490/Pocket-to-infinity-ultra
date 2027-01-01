"""Audit independent display rounding of exact expected counts, without allocation."""
import sys,json
from fractions import Fraction as F
from contingency import evaluate as exact,load
from decimal_display import rounded
def evaluate(d):
    if type(d) is not dict or set(d)!={'counts','places','mode'} or type(d['places']) is not int or not 0<=d['places']<=40 or d['mode'] not in ('half_even','half_up'):raise ValueError('schema')
    r=exact({'counts':d['counts']});n,k=r['rows'],r['columns'];rs=[F(0)]*n;cs=[F(0)]*k;cells=[]
    for c in r['cells']:
        x=c['expected'];y=rounded(F(x),d['places'],d['mode']) if x is not None else None
        if y is not None:
            v=F(y['display_exact']);rs[c['row']]+=v;cs[c['column']]+=v
        cells.append(dict(c,display_expected=y['display'] if y is not None else None,display_error=y['error'] if y is not None else None,display_tie=y['tie'] if y is not None else None))
    total=r['total'];known=total!=0
    return dict(r,cells=cells,places=d['places'],mode=d['mode'],display_row_totals=list(map(str,rs)) if known else [None]*n,display_column_totals=list(map(str,cs)) if known else [None]*k,display_row_errors=[str(v-w) for v,w in zip(rs,r['row_totals'])] if known else [None]*n,display_column_errors=[str(v-w) for v,w in zip(cs,r['column_totals'])] if known else [None]*k,display_total=str(sum(rs)) if known else None,display_total_error=str(sum(rs)-total) if known else None,display_scope='Independently round each theoretical expected count for display; exact reference remains authoritative. Display margins may drift; no balancing, allocation or inferred precision.')
if __name__=='__main__':
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),indent=2,sort_keys=True,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
