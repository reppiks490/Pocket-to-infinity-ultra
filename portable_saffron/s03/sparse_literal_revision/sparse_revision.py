"""Sparse literal revision with explicit complete row-ID rosters."""
import json,re,sys
from literal_revision import compare,validate,parse,MAX_JSON
from literal_grid_units import units
STATES=('absent','null','invalid','observed')
def decode(t):
    if type(t) is not dict or set(t)!={'header','rows'}:raise ValueError('snapshot')
    h=t['header'];validate(dict(header=h,rows=[]))
    rows=t['rows']
    if type(rows) is not list or len(rows)>256:raise ValueError('row bounds')
    total=sum(units(v) for v in h);seen=set();cells={};stats=dict.fromkeys(STATES,0)
    for row in rows:
        if type(row) is not dict or set(row)!={'id','cells'}:raise ValueError('row schema')
        i,c=row['id'],row['cells']
        if type(i) is not str or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,63}',i) or i in seen:raise ValueError('row identity')
        seen.add(i)
        if type(c) is not list or len(c)!=len(h):raise ValueError('width')
        vals=[]
        for x in c:
            if type(x) is not dict or not set(x)<={'value'}:raise ValueError('cell schema')
            v=x.get('value');value=None
            if 'value' not in x:state='absent'
            elif v is None:state='null'
            elif type(v) is not str:state='invalid'
            else:
                try:u=units(v)
                except ValueError:state='invalid'
                else:state='observed';value=v;total+=u
            if total>262144:raise ValueError('literal budget')
            vals.append(dict(state=state,value=value));stats[state]+=1
        cells[i]=vals
    return h,cells,stats
def compare_sparse(d):
    if type(d) is not dict or set(d)!={'before','after'}:raise ValueError('comparison schema')
    h,a,as_=decode(d['before']);k,b,bs=decode(d['after'])
    if h!=k:raise ValueError('header changes require separate schema review')
    shared=[i for i in a if i in b];counts=dict(comparable=0,changed=0,unchanged=0,unavailable=0);details=[]
    for i in shared:
        for j,(x,y) in enumerate(zip(a[i],b[i])):
            if x['state']=='observed' and y['state']=='observed':
                state='changed' if x['value']!=y['value'] else 'unchanged';counts['comparable']+=1;counts[state]+=1
            else:state='unavailable';counts[state]+=1
            details.append(dict(id=i,column=j,before_state=x['state'],after_state=y['state'],state=state,before=x['value'],after=y['value']))
    full=all(x['state']=='observed' for v in (a,b) for r in v.values() for x in r)
    def exact(v):return dict(header=h,rows=[dict(id=i,cells=[x['value'] for x in r]) for i,r in v.items()])
    return dict(header=h,before_rows=len(a),after_rows=len(b),before_states=as_,after_states=bs,added_ids=[i for i in b if i not in a],removed_ids=[i for i in a if i not in b],shared_rows=len(shared),shared_declared_cells=len(shared)*len(h),shared_cell_counts=counts,details=details,full_comparison=compare(dict(before=exact(a),after=exact(b))) if full else None,scope='Explicit ID lists are complete rosters; absent cell entries are unknown, not empty. Empty and whitespace literal strings are observed values. No imputation; full exact comparison only when all cells on both snapshots are observed.')
if __name__=='__main__':
    try:print(json.dumps(compare_sparse(parse(sys.stdin.read(MAX_JSON+1))),sort_keys=True,ensure_ascii=False,indent=2))
    except (ValueError,TypeError,UnicodeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
