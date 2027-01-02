"""Independent finite identity and literal coverage comparator."""
import itertools,json
from literal_revision import compare
from sparse_revision import compare_sparse
def snap(r):return dict(header=['V'],rows=[dict(id=k,cells=[v]) for k,v in r])
def run():
 possible=[]
 for n in range(4):
    for ids in itertools.permutations('abc',n):
      for vals in itertools.product(('','x'),repeat=n):possible.append(list(zip(ids,vals)))
 cases=naive=0
 for a,b in itertools.product(possible,repeat=2):
    r=compare(dict(before=snap(a),after=snap(b)))
    ids1=[x[0] for x in a];ids2=[x[0] for x in b]
    shared=[i for i in ids1 if i in ids2];after_shared=[i for i in ids2 if i in ids1]
    mod=sum(next(v for k,v in a if k==i)!=next(v for k,v in b if k==i) for i in shared)
    expected=dict(added=sum(i not in ids1 for i in ids2),removed=sum(i not in ids2 for i in ids1),modified=mod,unchanged=len(shared)-mod)
    assert r['counts']==expected and r['shared_changed_cells']==mod
    assert r['shared_rank_changed_rows']==sum(x!=y for x,y in zip(shared,after_shared))
    for x in r['details']:
       i=x['id'];assert x['before_index']==(ids1.index(i) if i in ids1 else None);assert x['after_index']==(ids2.index(i) if i in ids2 else None)
    naive+=sum(x[1]!=y[1] for x,y in zip(a,b))!=mod;cases+=1
 states=[({},'absent',None),({'value':None},'null',None),({'value':True},'invalid',None),({'value':''},'observed',''),({'value':' '},'observed',' '),({'value':'x'},'observed','x')]
 sparse=0
 for x,y,z,w in itertools.product(states,repeat=4):
    r=compare_sparse(dict(before=dict(header=['V'],rows=[dict(id='a',cells=[x[0]]),dict(id='b',cells=[y[0]])]),after=dict(header=['V'],rows=[dict(id='a',cells=[z[0]]),dict(id='b',cells=[w[0]])])))
    counts=dict(comparable=0,changed=0,unchanged=0,unavailable=0)
    for a,b in [(x,z),(y,w)]:
       if a[1]==b[1]=='observed':counts['comparable']+=1;counts['changed' if a[2]!=b[2] else 'unchanged']+=1
       else:counts['unavailable']+=1
    assert r['shared_cell_counts']==counts and (r['full_comparison'] is not None)==(counts['unavailable']==0);sparse+=1
 return dict(snapshot_pairs=cases,positional_comparison_disagreements=naive,sparse_cases=sparse,mismatches=0,scope='Independent finite stable-ID and sparse literal comparisons. Actual local; no external files or host activation.')
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
