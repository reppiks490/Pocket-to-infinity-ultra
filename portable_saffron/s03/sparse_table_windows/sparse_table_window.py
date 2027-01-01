"""Sparse rectangular table totals with explicit observed denominators."""
import json,sys
from table_window import settings,parse,load,prefix,subtotal,bounded,F
from table_window_display import project
STATES=('absent','null','blank','invalid','observed')
def sparse(d):
    if not isinstance(d,dict) or set(d)!={'table','windows','places','mode'}:raise ValueError('schema')
    a,q,h,w=settings({k:v for k,v in d.items() if k not in ('places','mode')});records=[];table=[];counts=dict.fromkeys(STATES,0);states=[]
    for i,row in enumerate(a):
        line=[];ss=[]
        for j,r in enumerate(row):
            if not isinstance(r,dict) or set(r)-{'value'}:raise ValueError('cell schema')
            raw=r.get('value');v=None
            if 'value' not in r:s='absent'
            elif raw is None:s='null'
            elif isinstance(raw,str) and not raw.strip():s='blank'
            else:
                try:v=parse(raw);s='observed'
                except ValueError:s='invalid'
            ss.append(s);counts[s]+=1;line.append(v)
            records.append(dict(row=i,column=j,present='value' in r,raw=raw,state=s,exact=str(v) if v is not None else None))
        table.append(line);states.append(ss)
    # Internal zero contribution used only to aggregate the explicitly observed subset.
    p=prefix([[v if v is not None else F(0) for v in row] for row in table])
    ps={s:prefix([[F(int(x==s)) for x in row] for row in states]) for s in STATES};out=[]
    for x,v in enumerate(q):
        i,j,k,l=v;n=(k-i)*(l-j);c={s:int(subtotal(z,v)) for s,z in ps.items()}
        known=c['observed'];t=subtotal(p,v) if known else None;m=bounded(t/known) if known else None
        full=known==n
        out.append(dict(index=x,window=v,cells=n,counts=c,observed_cells=known,coverage=str(F(known,n)),known_total=str(t) if t is not None else None,known_mean=str(m) if m is not None else None,total=str(t) if full else None,mean=str(m) if full else None,complete=full))
    r=dict(rows=h,columns=w,table=[[str(v) if v is not None else None for v in row] for row in table],input_records=records,counts=counts,windows=out,scope='Independent zero-based half-open abstract table windows. Observed-only totals and means use observed denominators; no observation yields null, not zero. Full aggregates require complete coverage. No imputation or physical/time interpretation.')
    return project(r,d['places'],d['mode'])
if __name__=='__main__':
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
