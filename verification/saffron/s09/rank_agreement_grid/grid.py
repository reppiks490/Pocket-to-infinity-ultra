"""Independent literal maximum all-unmatched midrank grid."""
import csv,io,json,hashlib
from pathlib import Path
from rank_agreement_csv import export,read_rows,FIELDS
def main():
    d=dict(pairs=[{}]*64,places=2,mode='half_even')
    states=('absent','null','blank','invalid','observed')
    keys=('kind','id','detail','side','state','index','complete','x_present','x_raw','x_state','x_exact','y_present','y_raw','y_state','y_exact','rank_x','rank_y','centered_product','matched_index')
    vals=[('declared_pairs',64),('complete_pairs',0),('coverage','0'),('complete_coverage',False),('status','insufficient_pairs'),('cross',None),('sum_x_square',None),('sum_y_square',None),('sign',None),('squared_agreement',None),('full_sign',None),('full_squared_agreement',None),('places',2),('mode','half_even'),('agreement_display',None),('scope','Descriptive midrank agreement on complete supplied pairs only; ranks computed after exclusion, observed-only result not full-data estimate. Full result only if all declared pairs complete. No imputation, inference, prediction, time, physical or financial use.')]
    r=[dict(kind='summary',id=k,detail=v) for k,v in vals]
    for side in ('x','y'):
        for s in states:r.append(dict(kind='state',side=side,state=s,detail=64 if s=='absent' else 0))
    for i in range(64):r.append(dict(kind='pair',index=i,complete=False,x_present=False,x_state='absent',y_present=False,y_state='absent'))
    raw=export(d);g=list(csv.reader(io.StringIO(raw,newline='')));assert tuple(g[0])==keys==FIELDS
    target=[[json.dumps(x.get(k),ensure_ascii=True,sort_keys=True,separators=(',',':')) for k in keys] for x in r]
    assert len(target)==90 and g[1:]==target and len(read_rows(raw))==90
    refused=0
    for z in (raw.replace('kind,','wrong,',1),raw.replace('null','NaN',1),raw+'x\r\n'):
        try:read_rows(z)
        except ValueError:refused+=1
    assert refused==3
    wrong=[x[:] for x in target];wrong[-1][keys.index('rank_x')]='"0"';assert wrong!=g[1:]
    return dict(rows=90,columns=19,exact_cells=1710,shape_refusals=refused,wrong_unmatched_rank_detected=True,max_csv_sha256=hashlib.sha256(raw.encode()).hexdigest(),source_sha256=hashlib.sha256(Path('rank_agreement_csv.py').read_bytes()).hexdigest(),scope='Independent literal maximum pure descriptive matched-pair grid. No Office or installed host.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
