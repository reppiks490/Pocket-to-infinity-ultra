"""Inert canonical typed CSV for abstract equality preimage."""
import csv,io,json,sys
from sparse_level import evaluate
FIELDS=('kind','id','x','x_raw_json','y','y_raw_json','state','edge','start','end','status','lower','upper','component','component_kind','lower_display','upper_display','lower_error','upper_error','display_width','width_error','collapsed_interval','touches_previous_display','detail')
def dump(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def rows(obj):
 r=evaluate(obj);data=r['observed_result'];pres=r['observed_presentation']
 for k in ('declared','observed','unavailable','complete','observed_status','complete_status','target','declared_edges','known_edges','unknown_edges','places','mode','scope'):
  yield dict(kind='summary',id=k,detail=r[k])
 for k,v in r['states'].items():yield dict(kind='summary',id='state_'+k,detail=v)
 for k in ('component_count','total_interval_width'):yield dict(kind='summary',id=k,detail=data[k])
 for k in ('quantum','endpoint_error_bound','width_error_bound'):yield dict(kind='summary',id=k,detail=pres[k])
 for x in r['records']:yield dict(kind='record',**x)
 for x in data['edges']:yield dict(kind='edge',**x)
 for x,y in zip(data['components'],pres['rows']):
  yield dict(kind='component',component_kind=x['kind'],lower=x['lower'],upper=x['upper'],**y)
def export(obj):
 s=io.StringIO(newline='');w=csv.writer(s,lineterminator='\r\n');w.writerow(FIELDS)
 for row in rows(obj):
  c=[dump(row.get(k)) for k in FIELDS]
  if any(len(x)>4096 for x in c):raise ValueError('cell exceeds 4096 encoded characters')
  w.writerow(c)
 return s.getvalue()
def read_rows(text):
 if len(text)>24_000_000:raise ValueError('CSV too large')
 it=csv.reader(io.StringIO(text,newline=''),strict=True)
 if tuple(next(it,[]))!=FIELDS:raise ValueError('unexpected columns')
 out=[]
 for row in it:
  if len(row)!=len(FIELDS) or len(out)>=214 or any(len(x)>4096 for x in row):raise ValueError('invalid shape')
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
