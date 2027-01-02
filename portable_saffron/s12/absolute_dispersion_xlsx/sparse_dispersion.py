"""Sparse observation coverage; conditional observed-only absolute dispersion."""
import json,sys
from fractions import Fraction as F
from dispersion import parse,load
from dispersion_display import evaluate
STATES=('absent','null','blank','invalid','observed')
def sparse(d):
    if type(d) is not dict or set(d)!={'values','places','mode'} or type(d['values']) is not list or not 1<=len(d['values'])<=128 or type(d['places']) is not int or not 0<=d['places']<=40 or d['mode'] not in ('half_even','half_up'):raise ValueError('schema')
    records=[];raw=[];indices=[];counts=dict.fromkeys(STATES,0)
    for i,x in enumerate(d['values']):
        if type(x) is not dict or set(x)-{'value'}:raise ValueError('record schema')
        v=x.get('value');q=None
        if 'value' not in x:s='absent'
        elif v is None:s='null'
        elif isinstance(v,str) and not v.strip():s='blank'
        else:
            try:q=parse(v);s='observed';raw.append(v);indices.append(i)
            except ValueError:s='invalid'
        counts[s]+=1;records.append(dict(index=i,present='value' in x,raw=v,state=s,value=str(q) if q is not None else None))
    k=len(raw);n=len(records);complete=k==n
    obs=evaluate(dict(values=raw,places=d['places'],mode=d['mode'])) if k else None
    if obs:
        for x,i in zip(obs['rows'],indices):x['original_index']=i
    return dict(declared=n,observed=k,coverage=str(F(k,n)),counts=counts,complete=complete,records=records,observed_subset=obs,full_metrics=obs if complete else None,places=d['places'],mode=d['mode'],scope='Abstract supplied rational observations only. Observed subset descriptive absolute deviations are conditional on known samples, not estimates of unavailable values. No missing value imputation; full result unavailable unless all declared indices observed. No anomaly classification, personal scoring, physical/safety-critical or financial interpretation.')
if __name__=='__main__':
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
