"""Fixed previously reviewed large CSV source grids, actual workbook XML replay."""
import csv,io,json,hashlib
from pathlib import Path
from literal_workbook_bundle import generate
from test_literal_workbook_bundle import audit
from csv_envelope import fixtures
from dispersion_csv import export
def run():
    grids={k:export(d) for k,d in fixtures().items()}
    # Fixed synthetic sample of separate category-pair toolkit; explicit input path.
    grids['category_pair']=Path('category-example.csv').read_bytes().decode('utf8')
    out={}
    for name,s in grids.items():
        raw=s.encode('utf8');rows=list(csv.reader(io.StringIO(s,newline=''),strict=True));d=dict(header=rows[0],rows=rows[1:])
        b=generate(d);assert b==generate(d);v=audit(d,b);v['source_csv_sha256']=hashlib.sha256(raw).hexdigest()
        if name=='complete':assert v['parts']==[89,57] and v['units']==[248633,170265]
        if name=='sparse':assert v['parts']==[121,25] and v['units']==[248282,55417]
        out[name]=v
    return dict(cases=out,scope='Actual isolated local ZIP/XML readback; original reviewed #1495 mixed-denominator CSV and separate #1463 category sample. No Office or native Pocket.')
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
