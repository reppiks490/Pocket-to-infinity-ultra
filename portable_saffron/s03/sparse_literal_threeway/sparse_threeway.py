"""Sparse three-way conflict review, with known lower bounds only."""
from sparse_revision import decode
from threeway_review import classify,review,CELL,parse,MAX_JSON
import json,sys
def observed(cell):return cell['state']=='observed'
def compare_sparse(d):
    if type(d) is not dict or set(d)!={'ancestor','left','right'}:raise ValueError('schema')
    decoded=[decode(d[k]) for k in ('ancestor','left','right')];h=decoded[0][0]
    if any(x[0]!=h for x in decoded):raise ValueError('header mismatch')
    A,L,R=[x[1] for x in decoded];rows=[];counts=dict.fromkeys((*CELL,'unavailable'),0);known_conflicts=partial_rows=0
    for i in dict.fromkeys([*A,*L,*R]):
        a,l,r=A.get(i),L.get(i),R.get(i)
        present=[v for v in (a,l,r) if v is not None]
        full=all(observed(x) for v in present for x in v);partial_rows+=not full
        conflict=False;cells=[]
        if a is None:
            if l is None or r is None:state='right_added' if l is None else 'left_added'
            else:
                conflict=any(observed(x) and observed(y) and x['value']!=y['value'] for x,y in zip(l,r))
                state='addition_conflict' if conflict else 'same_addition' if full else 'addition_unavailable'
        elif l is None or r is None:
            if l is None and r is None:state='both_removed'
            else:
                other=r if l is None else l
                conflict=any(observed(x) and observed(y) and x['value']!=y['value'] for x,y in zip(a,other))
                state='delete_edit_conflict' if conflict else ('left_removed' if l is None else 'right_removed') if full else 'delete_edit_unavailable'
        else:
            for j,(x,y,z) in enumerate(zip(a,l,r)):
                s=classify(x['value'],y['value'],z['value']) if all(observed(t) for t in (x,y,z)) else 'unavailable'
                counts[s]+=1;conflict|=s=='conflict'
                cells.append(dict(column=j,state=s,ancestor=x,left=y,right=z))
            state='known_cell_conflict' if conflict else 'fully_observed_common' if full else 'common_unavailable'
        known_conflicts+=conflict
        rows.append(dict(id=i,state=state,all_present_cells_observed=full,known_conflict=conflict,cells=cells))
    def snapshot(v):return dict(header=h,rows=[dict(id=i,cells=[x['value'] for x in r]) for i,r in v.items()])
    return dict(header=h,union_rows=len(rows),partial_rows=partial_rows,known_conflict_rows=known_conflicts,common_declared_cells=sum(counts.values()),common_comparable_cells=sum(counts.values())-counts['unavailable'],common_cell_counts=counts,details=rows,full_review=review(dict(ancestor=snapshot(A),left=snapshot(L),right=snapshot(R))) if partial_rows==0 else None,scope='Complete ID rosters. Known conflicts lower bound, partial rows may contain more. Unknowns never imputed. Common triple only if all three cells observed. No merged output or automatic resolution.')
if __name__=='__main__':
    try:print(json.dumps(compare_sparse(parse(sys.stdin.read(MAX_JSON+1))),sort_keys=True,ensure_ascii=False,indent=2))
    except (ValueError,TypeError,UnicodeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
