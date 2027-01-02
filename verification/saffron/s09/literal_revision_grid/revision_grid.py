"""Maximum schema and literal position checks, distinct before/after identities."""
import json,hashlib
from literal_revision import compare
from sparse_revision import compare_sparse
def fixtures():
 h=[f'C{i:02d}' for i in range(16)]
 a=dict(header=h,rows=[dict(id=f'r{i:03d}',cells=[f'{i}:{j}' for j in range(16)]) for i in range(256)])
 b=dict(header=h,rows=[dict(id=f'r{i:03d}',cells=[f'{i}:{j}' if j%2==0 else f'{i}:{j}🙂' for j in range(16)]) for i in reversed(range(1,257))])
 def sparse(t,side):
    return dict(header=t['header'],rows=[dict(id=r['id'],cells=[{} if j%4==0 and side==0 else {'value':None} if j%4==1 and side==1 else {'value':v} for j,v in enumerate(r['cells'])]) for r in t['rows']])
 return dict(before=a,after=b),dict(before=sparse(a,0),after=sparse(b,1))
def run():
 a,b=fixtures();r=compare(a);s=compare_sparse(b)
 assert r['counts']==dict(added=1,removed=1,modified=255,unchanged=0) and r['shared_changed_cells']==2040 and r['shared_rank_changed_rows']==254
 for x in r['details']:
    i=int(x['id'][1:])
    if 1<=i<=255:
        assert x['before_index']==i and x['after_index']==256-i
        assert [v['column'] for v in x['changes']]==list(range(1,16,2))
        for v in x['changes']:
            j=v['column'];assert v['before']==f'{i}:{j}' and v['after']==f'{i}:{j}🙂'
    elif i==0:assert x['status']=='removed' and len(x['before_cells'])==16
    else:assert x['status']=='added' and len(x['after_cells'])==16
 assert s['shared_declared_cells']==4080 and s['shared_cell_counts']==dict(comparable=2040,changed=1020,unchanged=1020,unavailable=2040) and s['full_comparison'] is None
 for x in s['details']:
    j=x['column'];assert x['state']==('unavailable' if j%4 in (0,1) else 'changed' if j%4==3 else 'unchanged')
 def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
 return dict(complete=dict(rows_each=256,columns=16,positions_each=4096,changed_shared=2040,union_rows=257,result_sha256=digest(r)),sparse=dict(shared_declared=4080,comparable=2040,unavailable=2040,result_sha256=digest(s)),scope='Independent maximum-schema position readback; actual isolated literal comparisons.')
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
