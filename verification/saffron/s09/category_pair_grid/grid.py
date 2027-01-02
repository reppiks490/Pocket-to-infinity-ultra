"""Independent maximum typed CSV grid readback for fixed synthetic fixtures."""
import csv,io,json,hashlib
from pairs_csv import export,read_rows
from sparse_pairs import sparse
def fixtures():
    pattern=[{}, {'count':None},{'count':' '},{'count':False},{'count':'=literal,"é"\r\n😀'},{'count':0},{'count':999999999999}]
    common=dict(places=40,mode='half_up')
    return dict(complete=dict(common,categories=[dict(id=f'C{i}',count=999999999999) for i in range(128)]),sparse=dict(common,categories=[dict(id=f'C{i}',**pattern[i%len(pattern)]) for i in range(128)]))
def check():
    output={}
    for name,d in fixtures().items():
        r=sparse(d);s=export(d);raw=list(csv.reader(io.StringIO(s,newline=''),strict=True));keys=raw[0]
        assert len(keys)==len(set(keys))==16 and len(raw)==164 and all(len(x)==16 for x in raw)
        rows=[dict(zip(keys,map(json.loads,x))) for x in raw[1:]]
        assert rows==read_rows(s)
        groups={k:[x for x in rows if x['kind']==k] for k in ('summary','state','metric','percentage_display','reconciliation','category')}
        assert [len(v) for v in groups.values()]==[9,5,12,4,5,128]
        assert {x['field']:x['detail'] for x in groups['summary']}=={k:r[k] for k in ('declared','observed','coverage','complete','recorded_total','full_total','places','mode','scope')}
        assert {x['state']:x['detail'] for x in groups['state']}==r['counts']
        for kind in ('metric','percentage_display','reconciliation'):
            for x in groups[kind]:
                for col,scope in [('observed_value','observed_subset'),('full_value','full_metrics')]:
                    z=r[scope];assert x[col]==((z if kind=='metric' else z[kind])[x['field']] if z else None)
        byid={x['id']:x for x in r['observed_subset']['rows']}
        for a,b in zip(groups['category'],r['records']):
            assert {k:a[k] for k in b}==b
            for k in ('share','same_with','same_without','share_pct','same_with_pct','same_without_pct'):assert a[k]==byid.get(a['id'],{}).get(k)
        if name=='sparse':
            assert groups['category'][4]['raw']=='=literal,"é"\r\n😀' and groups['category'][5]['count']==0
            assert all(x['full_value'] is None for x in groups['metric'])
        else:assert all(x['full_value']==x['observed_value'] for x in groups['metric'])
        refusals=0
        for bad in (s.replace(',field,',',kind,',1),s+'\r\n',s+','.join(['null']*16)+'\r\n'):
            try:read_rows(bad)
            except ValueError:refusals+=1
            else:raise AssertionError('shape accepted')
        assert s==export(d)
        output[name]=dict(rows=163,columns=16,positions=2608,sha256=hashlib.sha256(s.encode()).hexdigest(),max_cell=max(len(c) for row in raw[1:] for c in row),shape_refusals=refusals,exact_replay=True)
    return dict(results=output,total_positions=5216,scope='Synthetic literal typed CSV readback only; actual Office/browser/native host unverified.')
if __name__=='__main__':print(json.dumps(check(),indent=2,sort_keys=True))
