"""Exact fixed mixed-denominator CSV envelope, independent reader."""
import csv,io,json,hashlib
from benchmark import fixtures as baseline_fixtures
from dispersion_csv import export,read_rows
def fixtures():
    a=baseline_fixtures()['128']['values']
    return dict(complete=dict(values=[{'value':v} for v in a],places=40,mode='half_even'),sparse=dict(values=[{'value':'=literal,"é"\r\n😀'} if i==0 else {} if i%7==0 else {'value':v} for i,v in enumerate(a)],places=40,mode='half_even'))
def main():
    out={}
    for name,d in fixtures().items():
        s=export(d);raw=list(csv.reader(io.StringIO(s,newline=''),strict=True));assert len(raw)==147 and all(len(x)==22 for x in raw)
        rows=[dict(zip(raw[0],map(json.loads,x))) for x in raw[1:]]
        assert rows==read_rows(s);assert s==export(d)
        assert [x['index'] for x in rows if x['kind']=='record']==list(range(128))
        if name=='sparse':assert rows[18]['raw']=='=literal,"é"\r\n😀' and all(x['full_exact'] is None for x in rows if x['kind']=='metric')
        else:assert all(x['full_exact']==x['observed_exact'] for x in rows if x['kind']=='metric')
        size=len(s.encode());max_cell=max(len(c.encode('utf-16-le'))//2 for row in raw[1:] for c in row)
        assert max_cell<=4096
        out[name]=dict(sha256=hashlib.sha256(s.encode()).hexdigest(),csv_bytes=size,rows=146,columns=22,positions=3212,max_utf16_units=max_cell,exceeds_comparison_512KiB=size>524288,exact_replay=True)
    return dict(cases=out,scope='Fixed large distinct-denominator synthetic values, literal CSV, 512KiB illustrative, no Office/native/host qualification.')
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
