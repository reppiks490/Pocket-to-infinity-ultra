import csv,io,json,hashlib
from fractions import Fraction as F
from diff_csv import export
FIELDS='kind id order start end start_id end_id source_state raw_json exact rounded_exact rounded_inputs_first early_minus_exact different_display declared known unavailable early_error_bound different_display_count detail'.split()
def row(kind,id,**kw):return [dict(kind=kind,id=id,**kw).get(k) for k in FIELDS]
def run():
 known=[sum(all(n%8!=0 for n in range(i,i+j+1)) for i in range(64-j)) for j in range(9)]
 summary=dict(declared=64,observed=56,max_order=8,places=0,mode='half_even',total_cells=540,known_cells=sum(known),source_absent=8,source_null=0,source_blank=0,source_invalid=0,source_observed=56)
 ref=[row('summary',k,detail=v) for k,v in summary.items()]
 for j in range(9):
  ref.append(row('level',str(j),order=j,declared=64-j,known=known[j],unavailable=64-j-known[j],early_error_bound=str(F(2**j,2)),different_display_count=0))
  for i in range(64-j):
   ok=all(n%8!=0 for n in range(i,i+j+1));v=str(i if j==0 else 1 if j==1 else 0) if ok else None
   kw=dict(order=j,start=i,end=i+j,start_id=str(i),end_id=str(i+j),exact=v,rounded_exact=v,rounded_inputs_first=v,early_minus_exact='0' if ok else None,different_display=False if ok else None)
   if j==0:kw.update(source_state='observed' if ok else 'absent',raw_json=json.dumps(str(i)) if ok else None)
   ref.append(row('cell',f'{j}:{i}',**kw))
 items=[{'id':str(i),**({'value':str(i)} if i%8 else {})} for i in range(64)]
 b=export(dict(items=items,order=8,places=0,mode='half_even'));reader=csv.reader(io.StringIO(b,newline=''));assert next(reader)==FIELDS
 actual=[[json.loads(c) for c in r] for r in reader];assert actual==ref
 changes=[]
 for r,c,v in ((13,9,'0'),(14,7,'absent'),(12,15,55)):
  a=[x.copy() for x in actual];a[r][c]=v;assert a!=ref;changes.append([r,c])
 return {'rows':561,'columns':20,'positions':11220,'known_by_order':known,'declared_cells':540,'known_cells':sum(known),'mutated_cells_detected':changes,'mismatches':0,'csv_sha256':hashlib.sha256(b.encode()).hexdigest()}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
