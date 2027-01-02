import json,csv,io,hashlib
from pathlib import Path
from generated_roundtrip import roundtrip
from csv_envelope import fixtures
from dispersion_csv import export
def run():
    a={name:export(d) for name,d in fixtures().items()};a['category_pair']=Path('category-example.csv').read_bytes().decode()
    result={}
    for name,s in a.items():
        rows=list(csv.reader(io.StringIO(s,newline=''),strict=True));g=dict(header=rows[0],rows=rows[1:])
        r=roundtrip(g);r['csv_sha256']=hashlib.sha256(s.encode()).hexdigest()
        if name=='complete':assert r['parts']==[89,57]
        if name=='sparse':assert r['parts']==[121,25]
        result[name]=r
    return dict(cases=result,scope='Known original generated workbook static roundtrips, actual isolated.')
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
