"""Exact comparison of ordinary literal row snapshots with explicit IDs."""
import json,sys,re,hashlib
from literal_grid_units import units,parse,MAX_JSON
def sha(d):return hashlib.sha256(json.dumps(d,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def validate(t):
    if type(t) is not dict or set(t)!={'header','rows'}:raise ValueError('snapshot schema')
    h,r=t['header'],t['rows']
    if type(h) is not list or not 1<=len(h)<=16 or any(type(v) is not str or not v for v in h) or len(set(h))!=len(h):raise ValueError('literal header')
    total=sum(units(v) for v in h)
    if type(r) is not list or len(r)>256:raise ValueError('row limit')
    seen=set()
    for row in r:
        if type(row) is not dict or set(row)!={'id','cells'}:raise ValueError('row schema')
        i,c=row['id'],row['cells']
        if type(i) is not str or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,63}',i) or i in seen:raise ValueError('row identity')
        seen.add(i)
        if type(c) is not list or len(c)!=len(h):raise ValueError('width')
        total+=sum(units(v) for v in c)
        if total>262144:raise ValueError('snapshot text budget')
    return t
def compare(d):
    if type(d) is not dict or set(d)!={'before','after'}:raise ValueError('comparison schema')
    a,b=validate(d['before']),validate(d['after'])
    if a['header']!=b['header']:raise ValueError('header changes require separate schema review')
    A={r['id']:r['cells'] for r in a['rows']};B={r['id']:r['cells'] for r in b['rows']}
    ia={k:i for i,k in enumerate(A)};ib={k:i for i,k in enumerate(B)}
    shared=set(A)&set(B);ra={k:i for i,k in enumerate(k for k in A if k in shared)};rb={k:i for i,k in enumerate(k for k in B if k in shared)}
    details=[];counts=dict(added=0,removed=0,unchanged=0,modified=0);changed=rank_changed=0
    for k in list(A)+[k for k in B if k not in A]:
        before=A.get(k);after=B.get(k)
        changes=[] if k not in shared else [dict(column=i,before=x,after=y) for i,(x,y) in enumerate(zip(before,after)) if x!=y]
        status='added' if k not in A else 'removed' if k not in B else 'modified' if changes else 'unchanged'
        counts[status]+=1;changed+=len(changes)
        rank_diff=ra[k]!=rb[k] if k in shared else None;rank_changed+=rank_diff is True
        details.append(dict(id=k,status=status,before_index=ia.get(k),after_index=ib.get(k),shared_rank_changed=rank_diff,changes=changes,before_cells=before if status=='removed' else None,after_cells=after if status=='added' else None))
    return dict(header=a['header'],before_sha256=sha(a),after_sha256=sha(b),before_order=list(A),after_order=list(B),counts=counts,shared_changed_cells=changed,shared_rank_changed_rows=rank_changed,details=details,scope='Exact literal strings and stable IDs; no fuzzy identity or inferred move causality. Rank change among shared IDs excludes pure addition/removal shifts. Explicit source/target hash not signature or authority.')
if __name__=='__main__':
    try:print(json.dumps(compare(parse(sys.stdin.read(MAX_JSON+1))),sort_keys=True,ensure_ascii=False,indent=2))
    except (ValueError,TypeError,UnicodeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
