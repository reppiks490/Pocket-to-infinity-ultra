"""Typed sparse coordinate evidence, not reconstructed polygon geometry."""
import hashlib,json,sys,math
from pathlib import Path
from fractions import Fraction as F
if hashlib.sha256(Path(__file__).with_name('polygon.py').read_bytes()).hexdigest()!='bf03b935d3c7ed2f21c1b4f3c684bc38ad81497eef44caad34a150768a50acb0':raise ValueError('polygon pin mismatch')
from polygon import measure,num,need,unique
def classify(p,k):
 if k not in p:return 'absent',None
 v=p[k]
 if v is None:return 'null',None
 need(type(v) in (str,bool,int,float),'scalar coordinates only')
 if type(v) is str:need(len(v)<=128,'text bound')
 if type(v) is float:need(math.isfinite(v),'finite scalar')
 if type(v) is str and not v.strip():return 'blank',None
 try:return 'observed',num(v)
 except ValueError:return 'invalid',None
def audit(a):
 need(type(a) is dict and set(a)=={'points'} and type(a['points']) is list and 3<=len(a['points'])<=128,'schema or count')
 rows=[];coords=vertices=0;xs=[];ys=[]
 for i,p in enumerate(a['points']):
  need(type(p) is dict and set(p)<={'x','y'},'point schema')
  sx,x=classify(p,'x');sy,y=classify(p,'y')
  coords+=int(x is not None)+int(y is not None);vertices+=int(x is not None and y is not None)
  if x is not None:xs.append(x)
  if y is not None:ys.append(y)
  rows.append(dict(index=i,reported=p,x_state=sx,y_state=sy,x_exact=None if x is None else str(x),y_exact=None if y is None else str(y)))
 count=len(rows);status='incomplete';reason=None;measurement=None
 if vertices==count:
  try:measurement=measure(a);status='valid'
  except ValueError as e:status='invalid_geometry';reason=str(e)
 return dict(status=status,reason=reason,declared_vertices=count,complete_vertices=vertices,observed_coordinates=coords,vertex_coverage=str(F(vertices,count)),coordinate_coverage=str(F(coords,2*count)),observed_axis_bounds=dict(x_min=None if not xs else str(min(xs)),x_max=None if not xs else str(max(xs)),y_min=None if not ys else str(min(ys)),y_max=None if not ys else str(max(ys))),vertices=rows,measurement=measurement,scope='Observed axis bounds only when incomplete. No closing bridge, area, centroid or topology inferred from missing coordinates.')
if __name__=='__main__':
 try:
  s=sys.stdin.read(500001);need(len(s)<=500000,'input bound');print(json.dumps(audit(json.loads(s,object_pairs_hook=unique)),indent=2,sort_keys=True,allow_nan=False))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
