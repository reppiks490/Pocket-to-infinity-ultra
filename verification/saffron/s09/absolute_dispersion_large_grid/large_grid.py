"""Cross-check fixed large CSV with independent schema and single-copy expansion."""
import json,csv,io,hashlib
from csv_envelope import fixtures
from compact_dispersion import pack,expand,dump
from dispersion_csv import export,read_rows
from grid import reference
from sparse_dispersion import sparse
def main():
    out={}
    for name,d in fixtures().items():
        p=pack(d);expanded=expand(json.loads(dump(p)));assert dump(expanded)==dump(sparse(d))
        s=export(d);assert s==reference(d)
        a=list(csv.reader(io.StringIO(s,newline=''),strict=True));headers=a[0]
        rows=[dict(zip(headers,map(json.loads,x))) for x in a[1:]]
        r=[x for x in rows if x['kind']=='record'];assert len(r)==128 and len(rows)==146
        obs={x['original_index']:x for x in expanded['observed_subset']['rows']}
        for x,q in zip(r,expanded['records']):
            assert {k:x[k] for k in q}==q
            for col,key in [('absolute_from_mean','absolute_from_mean'),('absolute_from_median','absolute_from_median'),('value_display','display'),('mean_distance_display','mean_distance_display'),('median_distance_display','median_distance_display'),('observed_subset_index','index')]:
                assert x[col]==obs.get(x['index'],{}).get(key)
        for x in rows:
            if x['kind']!='metric':continue
            for pre,scope in [('observed','observed_subset'),('full','full_metrics')]:
                v=expanded[scope]
                for field,key in [('exact',None),('display','display'),('cf','counterfactual_round_first'),('delta','counterfactual_delta')]:
                    assert x[pre+'_'+field]==((v if key is None else v[key])[x['field']] if v else None)
        refusals=0
        for bad in (s.replace(',field,',',kind,',1),s+'\r\n',s+','.join(['null']*22)+'\r\n'):
            try:read_rows(bad)
            except ValueError:refusals+=1
            else:raise AssertionError('malformed grid accepted')
        out[name]=dict(csv_sha256=hashlib.sha256(s.encode()).hexdigest(),positions=146*22,record_rows=128,compact_roundtrip=True,reference_byte_match=True,shape_refusals=refusals)
    return dict(cases=out,total_positions=6424,scope='Single-copy expansion and independent literal CSV reference at fixed distinct-denominator boundary; actual Office/browser/host not run.')
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
