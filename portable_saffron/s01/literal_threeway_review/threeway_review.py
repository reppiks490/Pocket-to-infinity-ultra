"""Review three explicit literal snapshots; no automatic resolution."""
import json,sys
from literal_revision import validate,sha,parse,MAX_JSON
CELL=('unchanged','left_only','right_only','same_edit','conflict')
ROW=('unchanged','left_only','right_only','same_edit','compatible_distinct','cell_conflict','left_added','right_added','same_addition','addition_conflict','both_removed','left_removed','right_removed','delete_edit_conflict')
def classify(a,l,r):
    if l==a and r==a:return 'unchanged'
    if r==a:return 'left_only'
    if l==a:return 'right_only'
    if l==r:return 'same_edit'
    return 'conflict'
def review(d):
    if type(d) is not dict or set(d)!={'ancestor','left','right'}:raise ValueError('schema')
    ts=[validate(d[k]) for k in ('ancestor','left','right')];h=ts[0]['header']
    if any(t['header']!=h for t in ts):raise ValueError('header mismatch')
    A,L,R=[{x['id']:x['cells'] for x in t['rows']} for t in ts]
    ids=list(dict.fromkeys([*A,*L,*R]));rc=dict.fromkeys(ROW,0);cc=dict.fromkeys(CELL,0);details=[]
    for i in ids:
        a,l,r=A.get(i),L.get(i),R.get(i);cells=[]
        if a is None:
            state='right_added' if l is None else 'left_added' if r is None else 'same_addition' if l==r else 'addition_conflict'
        elif l is None or r is None:
            state='both_removed' if l is None and r is None else 'left_removed' if l is None and r==a else 'right_removed' if r is None and l==a else 'delete_edit_conflict'
        else:
            counts=dict.fromkeys(CELL,0)
            for j,(x,y,z) in enumerate(zip(a,l,r)):
                s=classify(x,y,z);counts[s]+=1;cc[s]+=1
                if s!='unchanged':cells.append(dict(column=j,state=s,ancestor=x,left=y,right=z))
            state='cell_conflict' if counts['conflict'] else 'unchanged' if counts['unchanged']==len(h) else 'left_only' if l!=a and r==a else 'right_only' if r!=a and l==a else 'same_edit' if l==r else 'compatible_distinct'
        rc[state]+=1;details.append(dict(id=i,state=state,cells=cells,ancestor_cells=a if a is None or l is None or r is None else None,left_cells=l if a is None or l is None or r is None else None,right_cells=r if a is None or l is None or r is None else None))
    common=set(A)&set(L)&set(R);orders=[[i for i in v if i in common] for v in (A,L,R)]
    order_state=classify(*orders)
    return dict(header=h,digests={k:sha(t) for k,t in zip(('ancestor','left','right'),ts)},row_counts=rc,cell_counts=cc,union_rows=len(ids),common_rows=len(common),common_cells=len(common)*len(h),conflict_rows=sum(rc[k] for k in ('cell_conflict','addition_conflict','delete_edit_conflict')),common_order_state=order_state,common_orders=dict(zip(('ancestor','left','right'),orders)),details=details,scope='Review only. No merged snapshot or auto-resolution. Cell counts only IDs present in all three. Order compares common IDs only; dual different order changes flagged for review, not proof incompatible. Added and removed ID placement not resolved.')
if __name__=='__main__':
    try:print(json.dumps(review(parse(sys.stdin.read(MAX_JSON+1))),sort_keys=True,ensure_ascii=False,indent=2))
    except (ValueError,TypeError,UnicodeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
