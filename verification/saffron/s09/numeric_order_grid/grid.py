"""Independent literal maximum descending numeric order table."""
import csv,io,json,hashlib
from pathlib import Path
from order_audit_csv import export,read_rows,FIELDS
def main():
    d={'positions':[{'value':str(i)} for i in range(128,0,-1)]}
    keys=('kind','field','detail','index','present','raw','state','value','earlier_less','earlier_equal','earlier_greater','sort_position','observed_index','full_index')
    meta=[('positions',128),('observed_count',128),('coverage','1'),('declared_pairs',8128),('observed_pairs',8128),('pair_coverage','1'),('complete',True),('scope','All observed earlier/later pairs, not just adjacent. No unknown value imputation; observed counts on an empty pair set are zero, fractions null, full counts only when every position is observed. Abstract numeric order, no ranking people, inference, prediction, physical/time or financial interpretation.')]
    for p in ('observed_','full_'):
        meta.extend((p+k,v) for k,v in [('less',0),('equal',0),('greater',8128),('inversion_fraction','1'),('nondecreasing',False)])
    r=[dict(kind='summary',field=k,detail=v) for k,v in meta]
    r.extend(dict(kind='state',state=s,detail=128 if s=='observed' else 0) for s in ('absent','null','blank','invalid','observed'))
    r.extend(dict(kind='position',index=i,present=True,raw=str(128-i),state='observed',value=str(128-i),earlier_less=0,earlier_equal=0,earlier_greater=i) for i in range(128))
    r.extend(dict(kind='sorted',sort_position=i,observed_index=127-i,full_index=127-i) for i in range(128))
    raw=export(d);g=list(csv.reader(io.StringIO(raw,newline=''),strict=True));assert tuple(g[0])==keys==FIELDS
    target=[[json.dumps(x.get(k),ensure_ascii=True,separators=(',',':'),sort_keys=True) for k in keys] for x in r]
    assert len(target)==279 and g[1:]==target and len(read_rows(raw))==279
    wrong=[x[:] for x in target];wrong[-1][keys.index('full_index')]='1';assert wrong!=g[1:]
    refused=0
    for s in (raw.replace('kind,','wrong,',1),raw.replace('null','NaN',1),raw+'x\r\n'):
      try:read_rows(s)
      except ValueError:refused+=1
    assert refused==3
    return dict(rows=279,columns=14,exact_cells=3906,shape_refusals=refused,wrong_sorted_index_detected=True,max_csv_sha256=hashlib.sha256(raw.encode()).hexdigest(),source_sha256=hashlib.sha256(Path('order_audit_csv.py').read_bytes()).hexdigest(),scope='Independent literal descending abstract numeric order grid; no Office/native host or people scoring.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
