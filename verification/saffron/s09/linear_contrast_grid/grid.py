"""Independent literal maximum all-absent/zero-weight contrast grid."""
import csv,io,json,hashlib
from pathlib import Path
from linear_contrast_csv import export,read_rows,FIELDS
def main():
    ids=['R'+str(i) for i in range(32)]
    cs=['C'+str(i) for i in range(16)]
    d=dict(rows=[dict(id=i) for i in ids],contrasts=[dict(id=c,weights=dict.fromkeys(ids,'0')) for c in cs],places=2,mode='half_even')
    metrics=('known_total','total','positive','negative','absolute','weight_sum','cancellation_fraction')
    keys=('kind','id','detail','row_id','contrast_id','present','raw','state','value','weight','contribution','contribution_state','determined_contributions','undetermined_contributions','observed_nonzero_weight','zero_weight_count','complete','offset_invariant')+metrics+tuple(k+'_display' for k in metrics)+tuple(k+'_display_delta' for k in metrics)+('contribution_display','contribution_display_delta','reconciliation_delta','known_reconciliation_delta','independent_sum_display','known_independent_sum_display')
    r=[dict(kind='summary',id=k,detail=v) for k,v in [('places',2),('mode','half_even'),('scope','Supplied abstract signed weighted contrasts. Zero weight yields a determined zero contribution even if value missing, never an observed value. Known subtotal uses determined contributions only; no determined contributions means null. Full total only when all contributions determined. No imputation, fitting, people scoring, inference, prediction or physical/time/financial use.')]]
    r.extend(dict(kind='state',state=s,detail=32 if s=='absent' else 0) for s in ('absent','null','blank','invalid','observed'))
    r.extend(dict(kind='row',id=i,present=False,state='absent') for i in ids)
    for c in cs:
        row=dict(kind='contrast',id=c,determined_contributions=32,undetermined_contributions=0,observed_nonzero_weight=0,zero_weight_count=32,complete=True,offset_invariant=True,reconciliation_delta='0',known_reconciliation_delta='0',independent_sum_display='0.00',known_independent_sum_display='0.00')
        for k in metrics[:-1]:row.update({k:'0',k+'_display':'0.00',k+'_display_delta':'0'})
        r.append(row)
        r.extend(dict(kind='term',row_id=i,contrast_id=c,weight='0',contribution='0',contribution_state='zero_weight',contribution_display='0.00',contribution_display_delta='0') for i in ids)
    raw=export(d);g=list(csv.reader(io.StringIO(raw,newline=''),strict=True));assert tuple(g[0])==keys==FIELDS
    target=[[json.dumps(x.get(k),ensure_ascii=True,separators=(',',':'),sort_keys=True) for k in keys] for x in r]
    assert len(target)==568 and g[1:]==target and len(read_rows(raw))==568
    wrong=[x[:] for x in target];wrong[40][keys.index('observed_nonzero_weight')]='32';assert wrong!=g[1:]
    refused=0
    for z in (raw.replace('kind,','wrong,',1),raw.replace('null','NaN',1),raw+'x\r\n'):
        try:read_rows(z)
        except ValueError:refused+=1
    assert refused==3
    return dict(rows=568,columns=45,exact_cells=25560,shape_refusals=refused,wrong_observation_detected=True,max_csv_sha256=hashlib.sha256(raw.encode()).hexdigest(),source_sha256=hashlib.sha256(Path('linear_contrast_csv.py').read_bytes()).hexdigest(),scope='Independent literal maximum abstract contrast grid; all 512 terms determined structural zero, no observed nonzero weight, no Office or native host.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
