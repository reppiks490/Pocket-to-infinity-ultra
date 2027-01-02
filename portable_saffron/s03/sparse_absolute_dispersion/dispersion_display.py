"""Exact signed decimal display and round-first counterfactual comparison."""
import json,sys
from fractions import Fraction as F
from dispersion import evaluate as exact,median,load
METRICS=('mean','median','mean_absolute_deviation_about_mean','mean_absolute_deviation_about_median','median_absolute_deviation','range')
def rounded(v,p,m):
    x=F(v);s=10**p;n=abs(x)*s;a,b=divmod(n.numerator,n.denominator)
    if 2*b>n.denominator or 2*b==n.denominator and (m=='half_up' or a%2):a+=1
    sign='-' if x<0 and a else '';digits=str(a).zfill(p+1)
    return sign+(digits[:-p]+'.'+digits[-p:] if p else digits)
def direct(a):
    n=len(a);mu=sum(a,F(0))/n;md=median(a);x=[abs(v-mu) for v in a];y=[abs(v-md) for v in a]
    return dict(zip(METRICS,map(str,(mu,md,sum(x,F(0))/n,sum(y,F(0))/n,median(y),max(a)-min(a)))))
def evaluate(d):
    if type(d) is not dict or set(d)!={'values','places','mode'} or type(d['places']) is not int or not 0<=d['places']<=40 or d['mode'] not in ('half_even','half_up'):raise ValueError('schema')
    p,m=d['places'],d['mode'];r=exact(dict(values=d['values']))
    dec={k:rounded(r[k],p,m) for k in METRICS}
    rows=[dict(x,display=rounded(x['value'],p,m),mean_distance_display=rounded(x['absolute_from_mean'],p,m),median_distance_display=rounded(x['absolute_from_median'],p,m)) for x in r['rows']]
    cf=direct([F(x['display']) for x in rows])
    return dict(r,rows=rows,places=p,mode=m,display=dec,counterfactual_round_first=cf,counterfactual_delta={k:str(F(cf[k])-F(r[k])) for k in METRICS},display_scope='Independent exact-rational fixed decimal display. Round-first metrics are an explicit counterfactual, never substitutes for authoritative originals. Rounded negative zero normalized to zero.')
if __name__=='__main__':
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
