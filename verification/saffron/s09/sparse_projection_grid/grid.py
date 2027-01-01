"""Independent maximum typed-grid expected data for abstract projection CSV."""
import csv,io,json,hashlib
from pathlib import Path
from projection_csv import export
FIELDS='kind id vector_state axis_state vector_raw_json axis_raw_json vector axis paired projection residual vector_display axis_display projection_display residual_display reconstruction_minus_exact reconstruction_minus_display detail'.split()
def main():
    items=[dict(id='r'+str(i),axis=str(i),**({'vector':str(i)} if i%2==0 else {})) for i in range(32)]
    text=export(dict(items=items,places=3,mode='half_up'))
    actual=list(csv.reader(io.StringIO(text,newline=''),strict=True))
    assert actual.pop(0)==FIELDS
    actual=[[json.loads(t) for t in r] for r in actual]
    expected=[]
    def row(**kw):return [kw.get(k) for k in FIELDS]
    def summary(k,v):expected.append(row(kind='summary',id=k,detail=v))
    for k,v in [('declared',32),('paired',16),('unpaired',16),('complete',False),('observed_status','defined'),('complete_status','unknown'),('places',3),('mode','half_up'),('scope','observed_paired_subspace_only')]:summary(k,v)
    for side in ['vector','axis']:
        for state in ['absent','null','blank','invalid','observed']:
            summary(side+'_'+state, 16 if side=='vector' and state in ['absent','observed'] else 32 if side=='axis' and state=='observed' else 0)
    n=str(4*15*16*31//6)
    for k,v in [('axis_norm_squared',n),('vector_norm_squared',n),('dot',n),('coefficient','1'),('projection_norm_squared',n),('residual_norm_squared','0'),('orthogonality_dot','0'),('cosine_squared','1'),('dot_sign',1)]:summary('observed_'+k,v)
    for k,v in [('quantum','1/1000'),('reconstruction_error_bound','1/1000'),('rounded_residual_dot_exact_axis','0'),('rounded_residual_dot_bound','3/25')]:summary(k,v)
    for i in range(32):
        pair=i%2==0;s=str(i)
        r=dict(kind='record',id='r'+s,axis_state='observed',axis_raw_json=json.dumps(s),axis=s,paired=pair,vector_state='observed' if pair else 'absent')
        if pair:r.update(vector_raw_json=json.dumps(s),vector=s,projection=s,residual='0',vector_display=s+'.000',axis_display=s+'.000',projection_display=s+'.000',residual_display='0.000',reconstruction_minus_exact='0',reconstruction_minus_display='0')
        expected.append(row(**r))
    assert len(expected)==len(actual)==64
    assert all(type(x) is type(y) and x==y for r,s in zip(actual,expected) for x,y in zip(r,s)), [(i,j,x,y) for i,(r,s) in enumerate(zip(actual,expected)) for j,(x,y) in enumerate(zip(r,s)) if x!=y]
    negative=0
    for i,j,val in [(32,6,None),(33,6,'0'),(0,17,31)]:
        changed=[r[:] for r in actual];changed[i][j]=val
        assert changed!=expected;negative+=1
    print(json.dumps(dict(evidence='actual isolated',rows=64,columns=18,positions=1152,mismatches=0,mutated_cells_disconfirmed=negative,csv_sha256=hashlib.sha256(text.encode()).hexdigest(),source_sha256=hashlib.sha256(Path('projection_csv.py').read_bytes()).hexdigest(),limitations='No spreadsheet application execution or installed host.'),sort_keys=True))
if __name__=='__main__':main()
