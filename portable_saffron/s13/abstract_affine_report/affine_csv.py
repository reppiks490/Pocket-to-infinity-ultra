"""Canonical JSON cells in inert CRLF CSV for abstract affine point coverage."""
import csv,io,json,sys
from sparse_affine import evaluate
FIELDS=('kind','id','x_state','y_state','x_raw_json','y_raw_json','x','y','transformed_x','transformed_y','display_x','display_y','display_minus_exact_x','display_minus_exact_y','collision_group','detail')
def dump(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def rows(obj):
 r=evaluate(obj)
 for k in ('declared','complete','incomplete','determinant','orientation','places','mode','distinct_exact_points','distinct_display_points'):
  yield dict(kind='summary',id=k,detail=r[k])
 for name in ('matrix','inverse'):
  for i in range(2):
   for j in range(3):yield dict(kind='summary',id=f'{name}_{i}_{j}',detail=r[name][i][j] if r[name] is not None else None)
 for axis,states in r['coordinate_states'].items():
  for state,n in states.items():yield dict(kind='summary',id=axis+'_'+state,detail=n)
 collisions={ident:i for i,g in enumerate(r['display_collisions']) for ident in g['ids']}
 for row in r['records']:
  v=dict(kind='record',**{k:row[k] for k in ('id','x_state','y_state','x_raw_json','y_raw_json','x','y')},collision_group=collisions.get(row['id']),detail=row['transformed'] is not None)
  for name in ('transformed','display','display_minus_exact'):
   for i,axis in enumerate(('x','y')):v[name+'_'+axis]=row[name][i] if row[name] is not None else None
  yield v
def export(obj):
 s=io.StringIO(newline='');w=csv.writer(s,lineterminator='\r\n');w.writerow(FIELDS)
 for row in rows(obj):
  c=[dump(row.get(k)) for k in FIELDS]
  if any(len(x)>4096 for x in c):raise ValueError('cell exceeds 4096 encoded characters')
  w.writerow(c)
 return s.getvalue()
def read_rows(text):
 if len(text)>2_000_000:raise ValueError('CSV too large')
 it=csv.reader(io.StringIO(text,newline=''),strict=True)
 if tuple(next(it,[]))!=FIELDS:raise ValueError('unexpected columns')
 out=[]
 for row in it:
  if len(row)!=len(FIELDS) or len(out)>=95 or any(len(x)>4096 for x in row):raise ValueError('invalid shape')
  v=[json.loads(x) for x in row]
  if [dump(x) for x in v]!=row:raise ValueError('noncanonical JSON cells')
  out.append(dict(zip(FIELDS,v)))
 return out
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  sys.stdout.buffer.write(export(json.loads(b)).encode())
 except (ValueError,UnicodeError,RecursionError,csv.Error) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
