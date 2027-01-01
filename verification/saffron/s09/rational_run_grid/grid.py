"""Independent literal maximum alternating sequence CSV grid."""
import csv,io,json,hashlib
from pathlib import Path
from run_length_csv import export,read_rows,FIELDS
def main():
    d={'positions':[{'value':str(i%2)} for i in range(256)]}
    keys=('kind','field','detail','index','present','raw','state','value','start','end','length')
    meta=[('positions',256),('observed_count',256),('coverage','1'),('observed_run_count',256),('longest_observed_run',1),('declared_adjacent_edges',255),('known_adjacent_edges',255),('adjacent_coverage','1'),('known_transitions',255),('full_transition_count',255),('full_run_count',256),('full_run_fraction','1'),('complete',True),('scope','Abstract ordered observations. Unknown values split observed runs and do not imply a transition. Known adjacent transitions use only pairs with both observed. Full statistics require full observation; no imputation, time, physical, predictive or financial interpretation.')]
    r=[dict(kind='summary',field=k,detail=v) for k,v in meta]
    r.extend(dict(kind='state',state=s,detail=256 if s=='observed' else 0) for s in ('absent','null','blank','invalid','observed'))
    r.extend(dict(kind='position',index=i,present=True,raw=str(i%2),state='observed',value=str(i%2)) for i in range(256))
    r.extend(dict(kind='run',start=i,end=i+1,length=1,value=str(i%2)) for i in range(256))
    raw=export(d);g=list(csv.reader(io.StringIO(raw,newline=''),strict=True));assert tuple(g[0])==keys==FIELDS
    expected=[[json.dumps(x.get(k),ensure_ascii=True,separators=(',',':'),sort_keys=True) for k in keys] for x in r]
    assert len(expected)==531 and g[1:]==expected and len(read_rows(raw))==531
    wrong=[x[:] for x in expected];wrong[9][2]='254';assert wrong!=g[1:]
    refused=0
    for z in (raw.replace('kind,','wrong,',1),raw.replace('null','NaN',1),raw+'x\r\n'):
      try:read_rows(z)
      except ValueError:refused+=1
    assert refused==3
    return dict(rows=531,columns=11,exact_cells=5841,shape_refusals=3,wrong_transition_count_detected=True,max_csv_sha256=hashlib.sha256(raw.encode()).hexdigest(),source_sha256=hashlib.sha256(Path('run_length_csv.py').read_bytes()).hexdigest(),scope='Independent literal maximum alternating abstract run grid; no Office or native host.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
