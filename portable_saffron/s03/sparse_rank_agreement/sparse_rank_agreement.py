"""Complete-pair descriptive midrank agreement with explicit missingness."""
import json,sys
from rank_agreement import parse,calculate,load,F
from rank_agreement_display import settings,project
STATES=('absent','null','blank','invalid','observed')
def field(r,key):
    raw=r.get(key);v=None
    if key not in r:s='absent'
    elif raw is None:s='null'
    elif isinstance(raw,str) and not raw.strip():s='blank'
    else:
        try:v=parse(raw);s='observed'
        except ValueError:s='invalid'
    return dict(present=key in r,raw=raw,state=s,exact=str(v) if v is not None else None),v
def sparse(d):
    if not isinstance(d,dict) or set(d)!={'pairs','places','mode'} or not isinstance(d['pairs'],list) or not 1<=len(d['pairs'])<=64:raise ValueError('schema')
    p,m=d['places'],d['mode'];settings(p,m);r=d['pairs'];groups=[];indices=[];records=[];cx=dict.fromkeys(STATES,0);cy=dict.fromkeys(STATES,0)
    for i,row in enumerate(r):
        if not isinstance(row,dict) or set(row)-{'x','y'}:raise ValueError('pair record')
        a,x=field(row,'x');b,y=field(row,'y');cx[a['state']]+=1;cy[b['state']]+=1;ok=x is not None and y is not None
        records.append(dict(index=i,x=a,y=b,complete=ok))
        if ok:groups.append((x,y));indices.append(i)
    out=calculate(groups)
    if not groups:out.update(cross=None,sum_x_square=None,sum_y_square=None)
    for row,i in zip(out['rows'],indices):row['source_index']=i
    full=len(groups)==len(r)
    out.update(declared_pairs=len(r),complete_pairs=len(groups),coverage=str(F(len(groups),len(r))),input_records=records,x_counts=cx,y_counts=cy,complete_coverage=full,full_squared_agreement=out['squared_agreement'] if full else None,full_sign=out['sign'] if full else None,scope='Descriptive midrank agreement on complete supplied pairs only; ranks computed after exclusion, observed-only result not full-data estimate. Full result only if all declared pairs complete. No imputation, inference, prediction, time, physical or financial use.')
    return project(out,p,m)
if __name__=='__main__':
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
