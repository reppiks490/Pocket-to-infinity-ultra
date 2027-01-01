"""Sparse exact numerical order, observed-pair denominators distinct from full."""
import sys,json
from order_audit import parse,load,analyze,F
STATES=('absent','null','blank','invalid','observed')
def sparse(d):
    if type(d) is not dict or set(d)!={'positions'} or type(d['positions']) is not list or not 1<=len(d['positions'])<=128:raise ValueError('order schema')
    raw=d['positions'];counts=dict.fromkeys(STATES,0);a=[];records=[]
    for i,r in enumerate(raw):
        if type(r) is not dict or set(r)-{'value'}:raise ValueError('position schema')
        x=r.get('value');v=None
        if 'value' not in r:s='absent'
        elif x is None:s='null'
        elif isinstance(x,str) and not x.strip():s='blank'
        else:
            try:v=parse(x);s='observed'
            except ValueError:s='invalid'
        counts[s]+=1;a.append(v);records.append(dict(present='value' in r,raw=x,state=s))
    q=analyze(a);n=len(a);k=q['observed_count'];p=n*(n-1)//2;known=q['pairs'];full=k==n
    r=dict(positions=n,observed_count=k,coverage=str(F(k,n)),declared_pairs=p,observed_pairs=known,pair_coverage=str(F(known,p)) if p else None,counts=counts,records=[dict(**x,**y) for x,y in zip(records,q['records'])],complete=full,observed_sorted_indices=q['stable_sorted_indices'],full_sorted_indices=q['stable_sorted_indices'] if full else None)
    for key in ('less','equal','greater','inversion_fraction','nondecreasing'):
        r['observed_'+key]=q[key];r['full_'+key]=q[key] if full else None
    r['scope']='All observed earlier/later pairs, not just adjacent. No unknown value imputation; observed counts on an empty pair set are zero, fractions null, full counts only when every position is observed. Abstract numeric order, no ranking people, inference, prediction, physical/time or financial interpretation.'
    return r
if __name__=='__main__':
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
