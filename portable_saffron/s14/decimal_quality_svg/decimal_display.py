"""Exact fixed-place rounding and signed display error; ordinary rational values."""
import sys,json
from fractions import Fraction
from decimal_representation import evaluate as inspect,parse,fixed,load
def rounded(x,places,mode):
    scaled=abs(x)*10**places;q,r=divmod(scaled.numerator,scaled.denominator)
    tie=2*r==scaled.denominator
    up=2*r>scaled.denominator or (tie and (mode=='half_up' or q%2==1))
    integer=(q+int(up))*(-1 if x<0 else 1)
    y=Fraction(integer,10**places);error=y-x
    return dict(display=fixed(integer,places),display_exact=str(y),error=str(error),abs_error=str(abs(error)),tie=tie,rounded=(error!=0),error_direction='above' if error>0 else 'below' if error<0 else 'exact')
def evaluate(d):
    if type(d) is not dict or set(d)!={'values','places','mode'} or d['mode'] not in ('half_even','half_up'):raise ValueError('rounding schema')
    core=inspect({'values':d['values'],'places':d['places']});out=[]
    for x in core['records']:
        out.append(dict(x,**rounded(parse(x['raw']),d['places'],d['mode'])))
    assert all(x['fits_places']==(not x['rounded']) for x in out)
    return dict(count=len(out),places=d['places'],mode=d['mode'],exact_count=sum(not x['rounded'] for x in out),rounded_count=sum(x['rounded'] for x in out),ties=sum(x['tie'] for x in out),max_abs_error=str(max(Fraction(x['abs_error']) for x in out)),records=out,scope='Declared fixed-place exact rational conversion error. Half-up ties away from zero, half-even ties to even scaled integer. Canonical unsigned zero. Display is not inferred input precision, physical or financial conclusion.')
if __name__=='__main__':
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),indent=2,sort_keys=True,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
