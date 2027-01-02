"""Maximum schema positions for literal three-way review, independent checks."""
import json,csv,io,hashlib
from threeway_csv import encode,decode
from threeway_review import review
KEYS=('ancestor','left','right')
def fixtures():
 h=[f'c{j:02d}' for j in range(16)]
 def make(ids,side,common):
    return dict(header=h,rows=[dict(id=i,cells=[(f'{i}:{j}' if not common or side==0 else f'{i}:{j}'+('L' if side==1 and j%4 in (0,3) else 'R' if side==2 and j%4 in (1,3) else 'S' if j%4==2 else '')) for j in range(16)]) for i in ids])
 ids=[f'r{i:03d}' for i in range(256)]
 c=dict(zip(KEYS,[make(ids,0,True),make(ids[::-1],1,True),make(ids[1:]+ids[:1],2,True)]))
 d={k:make([f'{k[0]}{i:03d}' for i in range(256)],0,False) for k in KEYS}
 return dict(common=c,disjoint=d)
def run():
 out={}
 for name,d in fixtures().items():
    v=review(d);s=encode(dict(kind='complete',data=d));r=[{k:json.loads(x) for k,x in row.items()} for row in csv.DictReader(io.StringIO(s,newline=''),strict=True)];assert len(decode(s))==len(r)
    if name=='common':
        assert v['common_rows']==256 and v['common_cells']==4096 and v['conflict_rows']==256 and v['common_order_state']=='conflict'
        assert all(v['cell_counts'][k]==1024 for k in ('left_only','right_only','same_edit','conflict'))
        assert len(r)==1+256+4096
        for x in r:
            if x['kind']=='cell':
                j=x['column'];assert x['status']==('left_only','right_only','same_edit','conflict')[j%4]
    else:
        assert v['union_rows']==768 and v['common_rows']==0 and v['conflict_rows']==0 and len(r)==13057
        assert v['row_counts']['both_removed']==v['row_counts']['left_added']==v['row_counts']['right_added']==256
        for x in r:
            if x['kind']=='structural_cell':assert sum(x[k+'_state']=='observed' for k in KEYS)==1
    out[name]=dict(rows=len(r),columns=13,positions=len(r)*13,csv_sha256=hashlib.sha256(s.encode()).hexdigest(),conflict_rows=v['conflict_rows'])
 return dict(cases=out,scope='Actual isolated maximum synthetic projection; review only, no merged output.')
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
