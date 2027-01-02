"""Sparse abstract category count evidence, with explicit conditional subset."""
import json,sys
from fractions import Fraction as F
from category_pairs import ID,load
from pair_display import evaluate
STATES=('absent','null','blank','invalid','observed')
def sparse(d):
    if type(d) is not dict or set(d)!={'categories','places','mode'} or type(d['categories']) is not list or not 1<=len(d['categories'])<=128 or type(d['places']) is not int or not 0<=d['places']<=40 or d['mode'] not in ('half_even','half_up'):raise ValueError('schema')
    records=[];observed=[];seen=set();counts=dict.fromkeys(STATES,0)
    for x in d['categories']:
        if type(x) is not dict or 'id' not in x or set(x)-{'id','count'} or not isinstance(x['id'],str) or not ID.fullmatch(x['id']) or x['id'] in seen:raise ValueError('category schema')
        i=x['id'];seen.add(i);v=x.get('count')
        if 'count' not in x:state='absent'
        elif v is None:state='null'
        elif isinstance(v,str) and not v.strip():state='blank'
        elif type(v) is int and 0<=v<=999999999999:state='observed';observed.append(dict(id=i,count=v))
        else:state='invalid'
        counts[state]+=1;records.append(dict(id=i,present='count' in x,raw=v,state=state,count=v if state=='observed' else None))
    n=len(records);k=len(observed);complete=n==k
    subset=evaluate(dict(categories=observed,places=d['places'],mode=d['mode'])) if k else None
    return dict(declared=n,observed=k,coverage=str(F(k,n)),counts=counts,complete=complete,recorded_total=sum(x['count'] for x in observed) if k else None,full_total=subset['total'] if complete else None,observed_subset=subset,full_metrics=subset if complete else None,records=records,places=d['places'],mode=d['mode'],scope='Abstract supplied categories only. Observed subset pair fractions are conditional on supplied valid counts, not the full population. Missing values never imputed. Full metrics available only when every count is observed; mathematically undefined fractions still null. No inference, individual ranking, sensitive classification, physical or financial interpretation.')
if __name__=='__main__':
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
