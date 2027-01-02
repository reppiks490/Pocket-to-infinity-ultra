"""Independent fixed-schema readback at 512 rows."""
import csv,io,json,hashlib
from budget_csv import encode,decode
def run():
    results=[]
    for name,rows,L in [('complete_singletons',[{'units':i%10} for i in range(512)],1),('alternating_gaps',[{'units':0} if i%2==0 else {} for i in range(512)],127),('invalid_and_infeasible',[{'units':10} if i%3==0 else {'units':None} if i%3==1 else {'units':False} for i in range(512)],1)]:
        data={'kind':'sparse','data':{'header_units':1,'row_limit':L,'unit_limit':10,'rows':rows}}
        s=encode(data); reader=csv.DictReader(io.StringIO(s,newline=''),strict=True)
        a=[{k:json.loads(v) for k,v in r.items()} for r in reader]
        summary=a[0]; rr=[r for r in a if r['kind']=='row'];runs=[r for r in a if r['kind']=='run'];parts=[r for r in a if r['kind']=='part']
        assert summary['data_rows']==512 and len(rr)==512
        observed=0;known=0;bad=0
        for i,(src,r) in enumerate(zip(rows,rr)):
            v=src.get('units');state='absent' if 'units' not in src else 'null' if v is None else 'observed' if type(v) is int else 'invalid'
            assert r['index']==i and r['state']==state and r['units']==(v if state=='observed' else None)
            if state=='observed':observed+=1;known+=v;bad+=v==10
            assert r['known_infeasible'] is (state=='observed' and v==10)
        assert summary['data_units']==known
        expected=(1,512) if name=='complete_singletons' else (256,256) if name=='alternating_gaps' else (171,0)
        assert (len(runs),len(parts))==expected
        for p in parts:
            i,j=p['start'],p['end_exclusive'];assert j==i+1 and rows[i].get('units')==p['data_units']
            assert p['literal_units']==p['data_units']+1 and p['unit_slack']==10-p['literal_units']
        assert len(decode(s))==len(a)
        results.append(dict(case=name,rows=len(a),columns=18,cells=len(a)*18,observed=observed,known_units=known,infeasible=bad,runs=len(runs),parts=len(parts),csv_sha256=hashlib.sha256(s.encode()).hexdigest()))
    return dict(cases=results,scope='Actual isolated synthetic projection; independent expected indices/states/counts. Office not run.')
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
