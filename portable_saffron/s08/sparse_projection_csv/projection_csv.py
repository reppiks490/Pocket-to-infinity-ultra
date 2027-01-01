"""Inert canonical typed CSV for abstract paired vector decomposition."""
import csv,io,json,sys
from sparse_projection import evaluate
FIELDS=('kind','id','vector_state','axis_state','vector_raw_json','axis_raw_json','vector','axis','paired','projection','residual','vector_display','axis_display','projection_display','residual_display','reconstruction_minus_exact','reconstruction_minus_display','detail')
METRICS=('axis_norm_squared','vector_norm_squared','dot','coefficient','projection_norm_squared','residual_norm_squared','orthogonality_dot','cosine_squared','dot_sign')
PRESENT=('quantum','reconstruction_error_bound','rounded_residual_dot_exact_axis','rounded_residual_dot_bound')
def dump(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def rows(obj):
 r=evaluate(obj)
 for k in ('declared','paired','unpaired','complete','observed_status','complete_status','places','mode','scope'):
  yield dict(kind='summary',id=k,detail=r[k])
 for side,states in r['states'].items():
  for k,v in states.items():yield dict(kind='summary',id=side+'_'+k,detail=v)
 for k in METRICS:yield dict(kind='summary',id='observed_'+k,detail=(r['observed_metrics'] or {}).get(k))
 for k in PRESENT:yield dict(kind='summary',id=k,detail=(r['observed_presentation'] or {}).get(k))
 for x in r['records']:
  row=dict(kind='record',**{k:v for k,v in x.items() if k!='presentation'})
  row.update(x['presentation'] or {})
  yield row
def export(obj):
 s=io.StringIO(newline='');w=csv.writer(s,lineterminator='\r\n');w.writerow(FIELDS)
 for row in rows(obj):
  c=[dump(row.get(k)) for k in FIELDS]
  if any(len(x)>4096 for x in c):raise ValueError('cell exceeds 4096 encoded characters')
  w.writerow(c)
 return s.getvalue()
def read_rows(text):
 if len(text)>5_000_000:raise ValueError('CSV too large')
 it=csv.reader(io.StringIO(text,newline=''),strict=True)
 if tuple(next(it,[]))!=FIELDS:raise ValueError('unexpected columns')
 out=[]
 for row in it:
  if len(row)!=len(FIELDS) or len(out)>=64 or any(len(x)>4096 for x in row):raise ValueError('invalid shape')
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
