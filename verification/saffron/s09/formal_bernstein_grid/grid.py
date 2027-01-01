"""Fixed synthetic max-grid readback; tests serialization, not host behavior."""
import csv,io,json,hashlib
from fractions import Fraction as F
from bernstein_csv import export,read_rows
from sparse_bernstein import sparse

def fixtures():
    common=dict(degree=12,queries=[f'{i}/63' for i in range(64)],places=40)
    pattern=[{}, {'value':None},{'value':' '},{'value':False},{'value':'=x,"é"\r\n😀'},{'value':'1/3'}]
    return {'complete':dict(common,coefficients=[{'value':'1/999999999999'}]*13),'sparse':dict(common,coefficients=[{'value':'0'}]+pattern*2)}

def check():
    results={}
    for name,d in fixtures().items():
        r=sparse(d);s=export(d)
        raw=list(csv.reader(io.StringIO(s,newline=''),strict=True))
        headers=raw[0]
        assert len(headers)==len(set(headers))==26 and len(raw)==108
        rows=[dict(zip(headers,map(json.loads,row))) for row in raw[1:]]
        assert all(len(row)==26 for row in raw)
        assert rows==read_rows(s)
        groups={k:[x for x in rows if x['kind']==k] for k in ('summary','state','coefficient','basis','bound','query')}
        assert [len(x) for x in groups.values()]==[8,5,13,13,4,64]
        assert {x['field']:x['detail'] for x in groups['summary']}=={k:r[k] for k in ('declared_coefficients','observed_coefficients','coverage','complete','degree','degree_padding','places','scope')}
        assert {x['state']:x['detail'] for x in groups['state']}==r['counts']
        for a,b in zip(groups['coefficient'],r['records']):
            assert {k:a[k] for k in b}==b
        for i,a in enumerate(groups['basis']):
            assert a['index']==i
            assert all(a[k]==(r[k][i] if r[k] is not None else None) for k in ('bernstein','left','right'))
        for a in groups['bound']:
            b=r['display_bounds'][a['field']] if r['display_bounds'] else None
            keys=('exact_low','exact_high','display_low','display_high','overhang_low','overhang_high','display_width','exact_width')
            assert [a[k] for k in keys]==(b['exact']+b['display']+b['overhang']+[b['display_width'],b['exact_width']] if b else [None]*8)
            if b:assert F(a['display_low'])<=F(a['exact_low'])<=F(a['exact_high'])<=F(a['display_high'])
        for a,b in zip(groups['query'],r['queries']):assert {k:a[k] for k in b}==b
        if name=='sparse':
            assert groups['query'][0]['full_value']=='0'
            assert all(a['full_value'] is None for a in groups['query'][1:])
            assert groups['coefficient'][5]['raw']=='=x,"é"\r\n😀'
        else:assert all(a['full_value'] is not None for a in groups['query'])
        refusals=0
        for bad in (s.replace(',field,',',kind,',1),s+raw[1][0]+'\r\n',s+'\r\n'):
            try:read_rows(bad)
            except ValueError:refusals+=1
            else:raise AssertionError('shape accepted')
        assert s==export(d)
        results[name]=dict(rows=107,columns=26,positions=2782,sha256=hashlib.sha256(s.encode()).hexdigest(),shape_refusals=refusals,max_cell=max(len(c) for row in raw[1:] for c in row),exact_replay=True)
    return dict(results=results,total_positions=5564,scope='Synthetic CSV encoding and exact readback only; no formula execution, native Office/browser or physical interpretation.')
if __name__=='__main__':print(json.dumps(check(),indent=2,sort_keys=True))
