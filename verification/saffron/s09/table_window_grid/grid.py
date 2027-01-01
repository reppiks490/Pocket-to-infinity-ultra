"""Independent literal maximum all-missing table window grid."""
import csv,io,json,hashlib
from pathlib import Path
from table_window_csv import export,read_rows,FIELDS
def main():
    d=dict(table=[[{}]*16 for _ in range(16)],windows=[[0,0,16,16]]*32,places=2,mode='half_even')
    states=('absent','null','blank','invalid','observed')
    keys=('kind','id','detail','row','column','present','raw','state','exact','index','window','cells','observed_cells','coverage','complete')+states+('known_total','known_mean','total','mean','known_total_display','known_mean_display','total_display','mean_display','known_reconciliation','reconciliation')
    r=[]
    for k,v in [('rows',16),('columns',16),('places',2),('mode','half_even'),('scope','Independent zero-based half-open abstract table windows. Observed-only totals and means use observed denominators; no observation yields null, not zero. Full aggregates require complete coverage. No imputation or physical/time interpretation.')]:r.append(dict(kind='summary',id=k,detail=v))
    for k in states:r.append(dict(kind='state',state=k,detail=256 if k=='absent' else 0))
    for i in range(16):
        for j in range(16):r.append(dict(kind='cell',row=i,column=j,present=False,state='absent'))
    for i in range(32):r.append(dict(kind='window',index=i,window=[0,0,16,16],cells=256,observed_cells=0,coverage='0',complete=False,absent=256,null=0,blank=0,invalid=0,observed=0))
    raw=export(d);g=list(csv.reader(io.StringIO(raw,newline='')));assert tuple(g[0])==keys==FIELDS
    target=[[json.dumps(x.get(k),ensure_ascii=True,sort_keys=True,separators=(',',':')) for k in keys] for x in r]
    assert len(target)==298 and g[1:]==target and len(read_rows(raw))==298
    refused=0
    for z in (raw.replace('kind,','wrong,',1),raw.replace('null','NaN',1),raw+'x\r\n'):
        try:read_rows(z)
        except ValueError:refused+=1
    assert refused==3
    wrong=[x[:] for x in target];wrong[-1][keys.index('known_total')]='"0"';assert wrong!=g[1:]
    return dict(rows=298,columns=30,exact_cells=8940,shape_refusals=refused,wrong_unknown_zero_detected=True,max_csv_sha256=hashlib.sha256(raw.encode()).hexdigest(),source_sha256=hashlib.sha256(Path('table_window_csv.py').read_bytes()).hexdigest(),scope='Independent literal maximum abstract table window grid; no observation remains null, no Office or native host.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
