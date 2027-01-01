"""Observed decimal representability and display quality without imputing missing records."""
import sys,json
from fractions import Fraction
from decimal_representation import parse,describe,load
from decimal_display import rounded
STATES=('absent','null','blank','invalid','observed')
FIELDS=('exact','denominator','power_two','power_five','residual_denominator','terminates','minimum_places','decimal','fits_places','display','display_exact','error','abs_error','tie','rounded','error_direction')
def sparse(d):
    if type(d) is not dict or set(d)!={'positions','places','mode'} or type(d['positions']) is not list or not 1<=len(d['positions'])<=128 or type(d['places']) is not int or not 0<=d['places']<=40 or d['mode'] not in ('half_even','half_up'):raise ValueError('schema')
    out=[];counts=dict.fromkeys(STATES,0)
    for i,r in enumerate(d['positions']):
        if type(r) is not dict or set(r)-{'value'}:raise ValueError('position schema')
        v=r.get('value');x=None
        if 'value' not in r:s='absent'
        elif v is None:s='null'
        elif isinstance(v,str) and not v.strip():s='blank'
        else:
            try:x=parse(v);s='observed'
            except ValueError:s='invalid'
        a=dict.fromkeys(FIELDS)
        if s=='observed':
            a=describe(x);a['fits_places']=a['terminates'] and a['minimum_places']<=d['places'];a.update(rounded(x,d['places'],d['mode']))
        counts[s]+=1;out.append(dict(index=i,present='value' in r,raw=v,state=s,**a))
    n=len(out);obs=counts['observed'];complete=obs==n;known=[x for x in out if x['state']=='observed']
    exact=sum(not x['rounded'] for x in known);rnd=obs-exact;ties=sum(x['tie'] for x in known);m=str(max(Fraction(x['abs_error']) for x in known)) if known else None
    return dict(positions=n,places=d['places'],mode=d['mode'],observed_count=obs,coverage=str(Fraction(obs,n)),complete=complete,counts=counts,observed_exact_count=exact,observed_rounded_count=rnd,observed_ties=ties,observed_max_abs_error=m,full_exact_count=exact if complete else None,full_rounded_count=rnd if complete else None,full_ties=ties if complete else None,full_max_abs_error=m if complete else None,records=out,scope='Observed finite decimal representability and display error only. Absent, null, blank, invalid remain unavailable. No inferred precision or imputation; full totals unavailable if incomplete. No physical/financial interpretation.')
if __name__=='__main__':
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),indent=2,sort_keys=True,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
