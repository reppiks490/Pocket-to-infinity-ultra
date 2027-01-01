import json,csv,io,hashlib
from fractions import Fraction as F
from affine_csv import export
FIELDS='kind id x_state y_state x_raw_json y_raw_json x y transformed_x transformed_y display_x display_y display_minus_exact_x display_minus_exact_y collision_group detail'.split()
def row(kind,id,**kw):return [dict(kind=kind,id=id,**kw).get(k) for k in FIELDS]
def run():
 mat=[['1','0','1'],['0','1','-1']]
 values=[];expected=[]
 for i in range(64):
  k=str(i);x=str(i)+'/100';norm=str(F(i,100));j=i%4
  v={'id':k};kw={}
  if j==2:kw.update(x_state='absent',x_raw_json=None,x=None)
  else:v['x']=x;kw.update(x_state='observed',x_raw_json=json.dumps(x),x=norm)
  if j==3:v['y']=None;kw.update(y_state='null',y_raw_json='null',y=None)
  else:v['y']='0';kw.update(y_state='observed',y_raw_json='"0"',y='0')
  complete=j<2;kw['detail']=complete
  if complete:
   a=F(i,100)+1;b=-1;dx=1 if i<50 else 2 # no complete i=50; exact half-even would also be 2
   kw.update(transformed_x=str(a),transformed_y=str(b),display_x=str(dx),display_y='-1',display_minus_exact_x=str(dx-a),display_minus_exact_y='0',collision_group=dx-1)
  expected.append(row('record',k,**kw));values.append(v)
 summary={'declared':64,'complete':32,'incomplete':32,'determinant':'1','orientation':'preserved','places':0,'mode':'half_even','distinct_exact_points':32,'distinct_display_points':2}
 for name,m in [('matrix',mat),('inverse',[['1','0','-1'],['0','1','1']])]:
  for i in range(2):
   for j in range(3):summary[f'{name}_{i}_{j}']=m[i][j]
 summary.update(x_absent=16,x_null=0,x_blank=0,x_invalid=0,x_observed=48,y_absent=0,y_null=16,y_blank=0,y_invalid=0,y_observed=48)
 ref=[row('summary',k,detail=v) for k,v in summary.items()]+expected
 data=export({'matrix':mat,'items':values,'places':0,'mode':'half_even'})
 reader=csv.reader(io.StringIO(data,newline=''));assert next(reader)==FIELDS
 actual=[[json.loads(c) for c in r] for r in reader];assert actual==ref
 changes=[]
 for r,c,v in ((31,14,None),(33,2,'observed'),(34,9,'-1')):
  a=[x.copy() for x in actual];a[r][c]=v;assert a!=ref;changes.append([r,c])
 return {'rows':95,'columns':16,'positions':1520,'declared':64,'complete':32,'incomplete':32,'collision_groups':2,'mutated_cells_detected':changes,'mismatches':0,'csv_sha256':hashlib.sha256(data.encode()).hexdigest()}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
