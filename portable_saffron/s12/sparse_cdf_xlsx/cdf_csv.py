"""Inert canonical typed CSV for abstract paired CDF comparison."""
import csv,io,json,sys
from sparse_cdf import evaluate
FIELDS=('kind','id','point','point_raw_json','a_state','b_state','a_raw_json','b_raw_json','a','b','paired','cdf_a','cdf_b','difference','next_width','area','cdf_a_display','cdf_b_display','difference_display','rounded_cdf_difference','difference_error','detail')
def dump(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def rows(obj):
 r=evaluate(obj);data=r['observed_result'] or {};pres=r['observed_presentation'] or {}
 for k in ('declared','paired','unpaired','complete','observed_status','complete_status','scope','places','mode'):
  yield dict(kind='summary',id=k,detail=r[k])
 for side,states in r['states'].items():
  for k,v in states.items():yield dict(kind='summary',id=side+'_'+k,detail=v)
 for k in ('count','total_a','total_b','cdf_area','max_cdf_difference'):yield dict(kind='summary',id='observed_'+k,detail=data.get(k))
 for k in ('quantum','area_display','rounded_cdf_area','area_error','area_error_bound'):yield dict(kind='summary',id=k,detail=pres.get(k))
 for x in r['records']:yield dict(kind='record',**x)
 for x,y in zip(data.get('rows',[]),pres.get('rows',[])):yield dict(kind='observed',**(x|y))
def export(obj):
 s=io.StringIO(newline='');w=csv.writer(s,lineterminator='\r\n');w.writerow(FIELDS)
 for row in rows(obj):
  c=[dump(row.get(k)) for k in FIELDS]
  if any(len(x)>4096 for x in c):raise ValueError('cell exceeds 4096 encoded characters')
  w.writerow(c)
 return s.getvalue()
def read_rows(text):
 if len(text)>16_000_000:raise ValueError('CSV too large')
 it=csv.reader(io.StringIO(text,newline=''),strict=True)
 if tuple(next(it,[]))!=FIELDS:raise ValueError('unexpected columns')
 out=[]
 for row in it:
  if len(row)!=len(FIELDS) or len(out)>=157 or any(len(x)>4096 for x in row):raise ValueError('invalid shape')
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
