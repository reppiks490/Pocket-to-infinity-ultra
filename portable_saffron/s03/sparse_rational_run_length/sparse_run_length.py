"""Explicit observation state and contiguous runs without bridging unknown values."""
import sys,json
from run_length import parse,load,evaluate,F
STATES=('absent','null','blank','invalid','observed')
def sparse(d):
    if type(d) is not dict or set(d)!={'positions'} or type(d['positions']) is not list or not 1<=len(d['positions'])<=256:raise ValueError('sequence schema')
    raw=d['positions'];counts=dict.fromkeys(STATES,0);records=[]
    for i,r in enumerate(raw):
        if type(r) is not dict or set(r)-{'value'}:raise ValueError('position schema')
        x=r.get('value');v=None
        if 'value' not in r:s='absent'
        elif x is None:s='null'
        elif isinstance(x,str) and not x.strip():s='blank'
        else:
            try:v=parse(x);s='observed'
            except ValueError:s='invalid'
        counts[s]+=1;records.append(dict(index=i,present='value' in r,raw=x,state=s,value=str(v) if v is not None else None))
    n=len(records);k=counts['observed'];a=[r['value'] for r in records]
    runs=[];start=0
    while start<n:
        if a[start] is None:start+=1;continue
        end=start+1
        while end<n and a[end]==a[start]:end+=1
        runs.append(dict(start=start,end=end,length=end-start,value=a[start]));start=end
    edges=[(x,y) for x,y in zip(a,a[1:]) if x is not None and y is not None]
    known=len(edges);trans=sum(x!=y for x,y in edges);full=k==n
    return dict(positions=n,records=records,counts=counts,observed_count=k,coverage=str(F(k,n)),observed_runs=runs,observed_run_count=len(runs) if k else None,longest_observed_run=max((r['length'] for r in runs),default=None),declared_adjacent_edges=n-1,known_adjacent_edges=known,adjacent_coverage=str(F(known,n-1)) if n>1 else None,known_transitions=trans if known else None,full_transition_count=trans if full else None,full_run_count=len(runs) if full else None,full_run_fraction=str(F(len(runs),n)) if full else None,complete=full,scope='Abstract ordered observations. Unknown values split observed runs and do not imply a transition. Known adjacent transitions use only pairs with both observed. Full statistics require full observation; no imputation, time, physical, predictive or financial interpretation.')
if __name__=='__main__':
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
