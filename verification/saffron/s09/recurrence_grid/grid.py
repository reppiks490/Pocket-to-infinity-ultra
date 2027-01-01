"""Independent literal maximum-grid fixture, no producer rows used for expected."""
import csv,io,json,hashlib
from pathlib import Path
from recurrence_csv import export,read_rows,FIELDS
def main():
    d=dict(coefficients=['1']+['0']*7,seeds=[{}]*8,bias='0',terms=32,places=2,mode='half_even')
    keys=('kind','index','lag','id','detail','present','raw','state','constant','exact','display','display_residual','independent_sum_display','rounded_exact_display','reconciliation_residual')+tuple('w'+str(i) for i in range(8))
    r=[]
    for id,detail in [('order',8),('terms',32),('bias','0'),('places',2),('mode','half_even'),('exact_terms',0),('scope','Finite formal sequence only. Unknown seeds are independent unrestricted rational symbols; constant projection is not imputation; exact only if all unknown weights vanish. No fitting, prediction, time, or physical interpretation.')]:r.append(dict(kind='summary',id=id,detail=detail))
    for s in ('absent','null','blank','invalid','observed'):r.append(dict(kind='state',state=s,detail=8 if s=='absent' else 0))
    for i in range(8):r.append(dict(kind='seed',index=i,present=False,state='absent'))
    for i in range(8):r.append(dict(kind='coefficient',index=i,exact='1' if i==0 else '0'))
    def weights(j):return {'w'+str(i):'1' if i==j else '0' for i in range(8)}
    for i in range(32):r.append(dict(kind='term',index=i,constant='0',**weights(min(i,7))))
    for i in range(8,32):
        for j in range(1,9):
            r.append(dict(kind='contribution',index=i,lag=j,constant='0',exact=None if j==1 else '0',display=None if j==1 else '0.00',display_residual=None if j==1 else '0',**weights(7 if j==1 else -1)))
        r.append(dict(kind='reconciliation',index=i))
    raw=export(d);actual=list(csv.reader(io.StringIO(raw,newline='')));assert tuple(actual[0])==keys==FIELDS
    target=[[json.dumps(x.get(k),ensure_ascii=True,sort_keys=True,separators=(',',':')) for k in keys] for x in r]
    assert actual[1:]==target and len(target)==276;assert len(read_rows(raw))==276
    refused=0
    for z in (raw.replace('kind,','bad,',1),raw.replace('null','NaN',1),raw+'x\r\n'):
        try:read_rows(z)
        except ValueError:refused+=1
    assert refused==3
    wrong=[x[:] for x in target];wrong[-1][9]='"0"';assert wrong!=actual[1:]
    return dict(rows=276,columns=23,exact_cells=6348,shape_refusals=refused,wrong_exact_zero_detected=True,max_csv_sha256=hashlib.sha256(raw.encode()).hexdigest(),source_sha256=hashlib.sha256(Path('recurrence_csv.py').read_bytes()).hexdigest(),scope='Independent literal maximum finite formal recurrence typed grid. No Office, installed host, prediction or physical use.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
