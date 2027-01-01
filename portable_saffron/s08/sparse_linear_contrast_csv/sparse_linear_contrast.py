"""Sparse signed contrast determinacy with structural zero-weight contributions."""
import json,sys
from linear_contrast import settings,parse,load,bounded,F
from linear_contrast_display import project
STATES=('absent','null','blank','invalid','observed')
def sparse(d):
    if not isinstance(d,dict) or set(d)!={'rows','contrasts','places','mode'}:raise ValueError('schema')
    raw=d['rows']
    if not isinstance(raw,list) or not 1<=len(raw)<=32:raise ValueError('rows')
    for row in raw:
        if not isinstance(row,dict) or 'id' not in row or set(row)-{'id','value'}:raise ValueError('row schema')
    rows,cs,ids=settings(dict(rows=[{'id':r['id'],'value':'0'} for r in raw],contrasts=d['contrasts']))
    counts=dict.fromkeys(STATES,0);values=[];records=[]
    for r in raw:
        a=r.get('value');v=None
        if 'value' not in r:s='absent'
        elif a is None:s='null'
        elif isinstance(a,str) and not a.strip():s='blank'
        else:
            try:v=parse(a);s='observed'
            except ValueError:s='invalid'
        counts[s]+=1;values.append(v);records.append(dict(id=r['id'],present='value' in r,raw=a,state=s,value=str(v) if v is not None else None))
    out=[]
    for c in cs:
        w=[parse(c['weights'][k]) for k in ids]
        contrib=[F(0) if a==0 else bounded(a*b) if b is not None else None for a,b in zip(w,values)]
        kinds=['zero_weight' if a==0 else 'observed' if b is not None else 'undetermined' for a,b in zip(w,values)]
        vals=[v for v in contrib if v is not None];det=len(vals);full=det==len(ids);known=bounded(sum(vals,F(0))) if vals else None
        pos=bounded(sum((v for v in vals if v>0),F(0))) if vals else None;neg=bounded(sum((v for v in vals if v<0),F(0))) if vals else None;absolute=bounded(pos-neg) if vals else None;ws=bounded(sum(w,F(0)))
        fmt=lambda v:str(v) if v is not None else None
        out.append(dict(id=c['id'],weights=list(map(str,w)),contributions=list(map(fmt,contrib)),contribution_states=kinds,determined_contributions=det,undetermined_contributions=len(ids)-det,observed_nonzero_weight=sum(k=='observed' for k in kinds),zero_weight_count=sum(k=='zero_weight' for k in kinds),known_total=fmt(known),total=fmt(known) if full else None,positive=fmt(pos) if full else None,negative=fmt(neg) if full else None,absolute=fmt(absolute) if full else None,weight_sum=str(ws),offset_invariant=ws==0,cancellation_fraction=fmt(bounded(1-abs(known)/absolute)) if full and absolute else None,complete=full))
    r=dict(rows=records,counts=counts,contrasts=out,scope='Supplied abstract signed weighted contrasts. Zero weight yields a determined zero contribution even if value missing, never an observed value. Known subtotal uses determined contributions only; no determined contributions means null. Full total only when all contributions determined. No imputation, fitting, people scoring, inference, prediction or physical/time/financial use.')
    return project(r,d['places'],d['mode'])
if __name__=='__main__':
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
