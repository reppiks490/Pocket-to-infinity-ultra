"""Exact utilization, never an input to partition decisions."""
from fractions import Fraction
import json,sys
from row_budget import plan,load
def percent(n,d,places,mode):
    f=Fraction(100*n,d)
    scale=10**places
    q,r=divmod(f.numerator*scale,f.denominator)
    if 2*r>f.denominator or (2*r==f.denominator and (mode=='half-up' or q%2)):q+=1
    return dict(exact=str(f),display=f'{q//scale}.{q%scale:0{places}d}' if places else str(q),rounded_full=q==100*scale,actual_full=n==d,slack=d-n)
def report(d):
    if type(d) is not dict or set(d)!={'budget','places','mode'}:raise ValueError('schema')
    p,m=d['places'],d['mode']
    if type(p) is not int or not 0<=p<=40 or m not in ('half-even','half-up'):raise ValueError('display bounds')
    a=plan(d['budget'])
    parts=[dict(part=x['part'],rows=percent(x['data_rows'],a['row_limit'],p,m),units=percent(x['literal_units'],a['unit_limit'],p,m)) for x in a['parts']]
    return dict(plan=a,places=p,mode=m,utilization=parts,header_overhead=percent(a['repeated_header_units'],a['total_literal_units'],p,m) if a['total_literal_units'] else None,scope='Rounded percentages are display only; exact integer budgets govern fit. Header overhead unavailable when total units are zero.')
if __name__=='__main__':
    try:print(json.dumps(report(load(sys.stdin.read(65537))),indent=2,sort_keys=True))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
