"""Independent finite review oracle and sparse completion lower-bound checks."""
import itertools,json
from threeway_review import review
from sparse_threeway import compare_sparse
KEYS=('ancestor','left','right')
def cell(a,l,r):
    code=(a!=l,a!=r,l!=r)
    return {(False,False,False):'unchanged',(True,False,True):'left_only',(False,True,True):'right_only',(True,True,False):'same_edit',(True,True,True):'conflict'}[code]
def expected(a,l,r):
    mask=(a is not None,l is not None,r is not None)
    if mask==(False,False,False):return None
    if mask==(False,True,True):return 'same_addition' if l==r else 'addition_conflict'
    if mask==(True,False,True):return 'left_removed' if a==r else 'delete_edit_conflict'
    if mask==(True,True,False):return 'right_removed' if a==l else 'delete_edit_conflict'
    if mask!=(True,True,True):return {(False,True,False):'left_added',(False,False,True):'right_added',(True,False,False):'both_removed'}[mask]
    ss={cell(x,y,z) for x,y,z in zip(a,l,r)}-{'unchanged'}
    if 'conflict' in ss:return 'cell_conflict'
    if not ss:return 'unchanged'
    if len(ss)==1:return next(iter(ss))
    return 'compatible_distinct'
def snapshot(v,w=2):return dict(header=[str(i) for i in range(w)],rows=[] if v is None else [dict(id='r',cells=list(v))])
def run():
 vals=('', 'a','b');choices=[None,*itertools.product(vals,repeat=2)]
 n=0
 for a,l,r in itertools.product(choices,repeat=3):
    t=review(dict(zip(KEYS,map(snapshot,(a,l,r)))));s=expected(a,l,r)
    assert (t['details'][0]['state'] if t['details'] else None)==s;n+=1
    assert t['conflict_rows']==int(s in ('cell_conflict','addition_conflict','delete_edit_conflict'))
    if all(v is not None for v in (a,l,r)):
      assert t['cell_counts']['conflict']==sum(cell(*x)=='conflict' for x in zip(a,l,r))
 # None row, absent cell, null, invalid, and three observed literals.
 raw=[None,{},dict(value=None),dict(value=True),*(dict(value=v) for v in vals)]
 sp=lower=completion=0
 for xs in itertools.product(raw,repeat=3):
    d={k:snapshot(None if x is None else [x],1) for k,x in zip(KEYS,xs)}
    t=compare_sparse(d)
    opts=[[None] if x is None else [(x['value'],)] if type(x.get('value')) is str else [(v,) for v in vals] for x in xs]
    possible=[expected(*v) in ('cell_conflict','addition_conflict','delete_edit_conflict') for v in itertools.product(*opts)]
    assert not t['known_conflict_rows'] or all(possible)
    assert t['full_review'] is not None if all(len(v)==1 for v in opts) else t['full_review'] is None
    lower+=t['known_conflict_rows'];completion+=len(possible);sp+=1
 orders=list(itertools.permutations('abc'));o=0
 for a,l,r in itertools.product(orders,repeat=3):
    d={k:dict(header=['v'],rows=[dict(id=i,cells=['']) for i in v]) for k,v in zip(KEYS,(a,l,r))}
    t=review(d);assert t['common_order_state']==cell(a,l,r);o+=1
 return dict(complete_row_vectors=n,sparse_cases=sp,sparse_completion_checks=completion,known_conflict_lower_bound_cases=lower,order_vectors=o,mismatches=0,scope='Finite independent truth table, sparse completion lower bound in supplied finite alphabet; no auto-resolution.')
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
