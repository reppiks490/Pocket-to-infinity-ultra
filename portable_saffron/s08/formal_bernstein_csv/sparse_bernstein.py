"""Sparse supplied formal polynomial coefficients: no missing coefficient imputation."""
import sys,json
from fractions import Fraction as F
from bernstein import parse,load
from bernstein_display import evaluate
STATES=('absent','null','blank','invalid','observed')
BOUND_NAMES=('global','left','right','subdivision')
def sparse(d):
    if type(d) is not dict or set(d)!={'coefficients','degree','queries','places'} or type(d['coefficients']) is not list or not 1<=len(d['coefficients'])<=13 or type(d['degree']) is not int or not len(d['coefficients'])-1<=d['degree']<=12 or type(d['places']) is not int or not 0<=d['places']<=40 or type(d['queries']) is not list or not 1<=len(d['queries'])<=64:raise ValueError('schema')
    q=list(map(parse,d['queries']))
    if any(t<0 or t>1 for t in q):raise ValueError('query outside unit interval')
    raw=d['coefficients'];a=[];records=[];counts=dict.fromkeys(STATES,0)
    for i,c in enumerate(raw):
        if type(c) is not dict or set(c)-{'value'}:raise ValueError('coefficient schema')
        v=c.get('value');x=None
        if 'value' not in c:s='absent'
        elif v is None:s='null'
        elif isinstance(v,str) and not v.strip():s='blank'
        else:
            try:x=parse(v);s='observed'
            except ValueError:s='invalid'
        counts[s]+=1;a.append(x);records.append(dict(index=i,present='value' in c,raw=v,state=s,value=str(x) if x is not None else None))
    k=len(a);obs=counts['observed'];complete=obs==k;result=evaluate({'power':[c['value'] for c in raw],'degree':d['degree'],'queries':d['queries'],'places':d['places']}) if complete else None
    out=[]
    for i,t in enumerate(q):
        required=[j for j in range(k) if t**j!=0];known=[j for j in required if a[j] is not None]
        contribution=sum((a[j]*t**j for j in known),F(0));full=len(known)==len(required)
        out.append(dict(index=i,t=str(t),required_coefficients=len(required),required_observed=len(known),known_contribution=str(contribution) if known else None,full_value=str(contribution) if full else None,half='left' if t<=F(1,2) else 'right',half_bounds=result['queries'][i]['half_bounds'] if result else None))
    return dict(declared_coefficients=k,observed_coefficients=obs,coverage=str(F(obs,k)),complete=complete,counts=counts,degree=d['degree'],degree_padding=d['degree']+1-k,places=d['places'],records=records,bernstein=result['bernstein'] if result else None,left=result['left'] if result else None,right=result['right'] if result else None,**{name+'_bounds':result[name+'_bounds'] if result else None for name in BOUND_NAMES},display_bounds=result['display_bounds'] if result else None,queries=out,scope='Formal supplied unit-interval polynomial only. Missing coefficients never imputed; complete global/half enclosure requires every supplied coefficient observed. At a query, zero basis terms are irrelevant (e.g. higher powers at t=0); full value only with all nonzero basis terms observed. Explicit degree elevation outside supplied coefficient array is zero padding by definition. No exact-extrema claim, extrapolation, physical/targeting/predictive/financial use.')
if __name__=='__main__':
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),indent=2,sort_keys=True,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
