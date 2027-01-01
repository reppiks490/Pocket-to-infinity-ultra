"""Sparse formal recurrence; exact only if all unknown seed weights cancel."""
import json,sys
from recurrence import settings,parse,load,bounded,F
from recurrence_display import project
STATES=('absent','null','blank','invalid','observed')
def scale(v,w):return [bounded(x*w) for x in v]
def add(vs,k):return [bounded(sum((v[j] for v in vs),F(0))) for j in range(k+1)]
def value(v):return str(v[0]) if not any(v[1:]) else None
def form(v):return dict(constant=str(v[0]),unknown_weights=list(map(str,v[1:])),exact=value(v))
def sparse(d):
    if not isinstance(d,dict) or set(d)!={'coefficients','seeds','bias','terms','places','mode'}:raise ValueError('schema')
    c,s,b,n=settings({k:v for k,v in d.items() if k not in ('places','mode')});k=len(c)
    seeds=[];records=[];counts=dict.fromkeys(STATES,0)
    for i,r in enumerate(s):
        if not isinstance(r,dict) or set(r)-{'value'}:raise ValueError('seed record schema')
        raw=r.get('value');v=None
        if 'value' not in r:state='absent'
        elif raw is None:state='null'
        elif isinstance(raw,str) and not raw.strip():state='blank'
        else:
            try:v=parse(raw);state='observed'
            except ValueError:state='invalid'
        counts[state]+=1
        vec=[v if v is not None else F(0)]+[F(int(v is None and j==i)) for j in range(k)]
        seeds.append(vec);records.append(dict(index=i,present='value' in r,raw=raw,state=state,exact=str(v) if v is not None else None))
    vs=seeds[:];rows=[]
    for i in range(k,n):
        contrib=[scale(vs[i-j-1],w) for j,w in enumerate(c)];total=add(contrib+[[b]+[F(0)]*k],k);vs.append(total)
        rows.append(dict(index=i,previous_indices=list(range(i-1,i-k-1,-1)),contributions=list(map(value,contrib)),contribution_forms=list(map(form,contrib)),bias=str(b),value=value(total),form=form(total)))
    vals=list(map(value,vs))
    out=dict(order=k,coefficients=list(map(str,c)),seeds=list(map(value,seeds)),bias=str(b),terms=n,values=vals,rows=rows,forms=list(map(form,vs)),input_records=records,counts=counts,exact_terms=sum(v is not None for v in vals),scope='Finite formal sequence only. Unknown seeds are independent unrestricted rational symbols; constant projection is not imputation; exact only if all unknown weights vanish. No fitting, prediction, time, or physical interpretation.')
    return project(out,d['places'],d['mode'])
if __name__=='__main__':
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),indent=2,sort_keys=True,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
