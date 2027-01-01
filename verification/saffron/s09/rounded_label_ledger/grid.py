import json,csv,io,hashlib
from label_csv import export
FIELDS='kind id state raw_json display places mode quantum lower upper lower_closed upper_closed lower_binding upper_binding detail'.split()
def row(kind,id,**kw):return [dict(kind=kind,id=id,**kw).get(k) for k in FIELDS]
def run():
 items=[];records=[]
 for i in range(64):
  k=str(i);j=i%4;v={'id':k};kw={}
  if j==0:kw=dict(state='absent')
  elif j==3:v['label']=None;kw=dict(state='null',raw_json='null')
  else:
   d='0' if j==1 else '1';m='half_even' if j==1 else 'half_up';lbl=dict(display=d,places=0,mode=m);v['label']=lbl
   kw=dict(state='observed',raw_json=json.dumps(lbl,sort_keys=True,separators=(',',':')),display=d,places=0,mode=m,quantum='1',lower='-1/2' if j==1 else '1/2',upper='1/2' if j==1 else '3/2',lower_closed=True,upper_closed=j==1,lower_binding=j==2,upper_binding=j==1)
  items.append(v);records.append(row('record',k,**kw))
 summary=dict(declared=64,observed=32,unavailable=32,complete=False,complete_status='unknown',assumption='same_abstract_original',state_absent=16,state_null=16,state_blank=0,state_invalid=0,state_observed=32,observed_status='point',observed_lower='1/2',observed_upper='1/2',observed_lower_closed=True,observed_upper_closed=True)
 ref=[row('summary',k,detail=v) for k,v in summary.items()]+records
 b=export({'items':items});reader=csv.reader(io.StringIO(b,newline=''));assert next(reader)==FIELDS
 actual=[[json.loads(c) for c in r] for r in reader];assert actual==ref
 changes=[]
 for r,c,v in ((4,14,'point'),(17,13,False),(16,12,False)):
  a=[x.copy() for x in actual];a[r][c]=v;assert a!=ref;changes.append([r,c])
 return {'rows':80,'columns':15,'positions':1200,'declared':64,'observed':32,'observed_status':'point','complete_status':'unknown','observed_point':'1/2','lower_bindings':16,'upper_bindings':16,'mutated_cells_detected':changes,'mismatches':0,'csv_sha256':hashlib.sha256(b.encode()).hexdigest()}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
