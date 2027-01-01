"""Outward-only fixed-decimal display of exact formal Bernstein enclosures."""
import sys,json
from fractions import Fraction as F
from bernstein import evaluate as exact,load
def fixed(v,p):
    digits=str(abs(v)).zfill(p+1);return ('-' if v<0 else '')+(digits[:-p]+'.'+digits[-p:] if p else digits)
def enclose(pair,p):
    if type(p) is not int or not 0<=p<=40:raise ValueError('places')
    low,high=map(F,pair)
    if low>high:raise ValueError('bounds')
    scale=10**p;a=(low*scale).__floor__();b=(high*scale).__ceil__()
    l,u=F(a,scale),F(b,scale)
    return dict(exact=[str(low),str(high)],display=[fixed(a,p),fixed(b,p)],overhang=[str(low-l),str(u-high)],display_width=str(u-l),exact_width=str(high-low))
def evaluate(d):
    if type(d) is not dict or set(d)!={'power','degree','queries','places'} or type(d['places']) is not int or not 0<=d['places']<=40:raise ValueError('schema')
    r=exact({k:d[k] for k in ('power','degree','queries')});p=d['places']
    out={k:enclose(r[k+'_bounds'],p) for k in ('global','left','right','subdivision')}
    return dict(r,places=p,display_bounds=out,display_scope='Decimal display rounds lower bound downward and upper bound upward, never inward. The supplied formal interval enclosure is not necessarily exact extrema; no extrapolation or physical/targeting/predictive/financial interpretation.')
if __name__=='__main__':
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),indent=2,sort_keys=True,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
