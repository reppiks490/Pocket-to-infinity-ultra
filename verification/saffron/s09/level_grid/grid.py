"""Independent maximum typed equality preimage grid."""
import json,csv,io,hashlib
from level_csv import export
FIELDS='kind id x x_raw_json y y_raw_json state edge start end status lower upper component component_kind lower_display upper_display lower_error upper_error display_width width_error collapsed_interval touches_previous_display detail'.split()
def main():
 items=[dict(id='r'+str(i),x=str(2*i),y=str((-1)**i)) for i in range(64)]
 data=export(dict(items=items,target='0',places=3,mode='half_up'));actual=list(csv.reader(io.StringIO(data,newline=''),strict=True));assert actual.pop(0)==FIELDS;actual=[[json.loads(z) for z in r] for r in actual]
 exp=[]
 def add(**kw):exp.append([kw.get(k) for k in FIELDS])
 for k,v in [('declared',64),('observed',64),('unavailable',0),('complete',True),('observed_status','defined'),('complete_status','defined'),('target','0'),('declared_edges',63),('known_edges',63),('unknown_edges',0),('places',3),('mode','half_up'),('scope','known_vertices_and_adjacent_observed_edges_only'),('state_absent',0),('state_null',0),('state_blank',0),('state_invalid',0),('state_observed',64),('component_count',63),('total_interval_width','0'),('quantum','1/1000'),('endpoint_error_bound','1/2000'),('width_error_bound','1/1000')]:add(kind='summary',id=k,detail=v)
 for x in items:add(kind='record',**x,x_raw_json=json.dumps(x['x']),y_raw_json=json.dumps(x['y']),state='observed')
 for i in range(63):
  x=str(2*i+1);add(kind='edge',edge=i+1,start=str(2*i),end=str(2*i+2),status='point',lower=x,upper=x)
 for i in range(63):
  x=str(2*i+1);add(kind='component',component=i+1,component_kind='point',lower=x,upper=x,lower_display=x+'.000',upper_display=x+'.000',lower_error='0',upper_error='0',display_width='0',width_error='0',collapsed_interval=False,touches_previous_display=False)
 assert len(actual)==len(exp)==213
 assert all(type(a) is type(b) and a==b for r,s in zip(actual,exp) for a,b in zip(r,s))
 for i,j,v in [(23,4,None),(87,11,'0'),(150,21,True)]:
  altered=[r[:] for r in actual];altered[i][j]=v;assert altered!=exp
 print(json.dumps(dict(rows=213,columns=24,positions=5112,mismatches=0,mutations_rejected=3,csv_sha256=hashlib.sha256(data.encode()).hexdigest(),scope='actual isolated, no spreadsheet application'),sort_keys=True))
if __name__=='__main__':main()
