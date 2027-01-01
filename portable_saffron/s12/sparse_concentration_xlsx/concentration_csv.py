"""Inert canonical typed CSV for abstract descriptive concentration."""
import csv,io,json,sys
from sparse_concentration import evaluate
FIELDS=('kind','id','state','raw_json','value','rank','population_share','cumulative_share','population_share_display','population_share_error','cumulative_share_display','cumulative_share_error','detail')
def dump(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def rows(obj):
 r=evaluate(obj);data=r['observed_result'] or {};pres=r['observed_presentation'] or {}
 for k in ('declared','observed','unavailable','complete','observed_status','complete_status','scope','places','mode'):
  yield dict(kind='summary',id=k,detail=r[k])
 for k,v in r['states'].items():yield dict(kind='summary',id='state_'+k,detail=v)
 for k in ('count','total','mean','gini','max_gini'):yield dict(kind='summary',id='observed_'+k,detail=data.get(k))
 for k in ('quantum','error_bound','gini_display','gini_error'):yield dict(kind='summary',id=k,detail=pres.get(k))
 for x in r['records']:yield dict(kind='record',**x)
 for x,y in zip(data.get('rows',[]),pres.get('rows',[])):yield dict(kind='rank',**(x|y))
def export(obj):
 s=io.StringIO(newline='');w=csv.writer(s,lineterminator='\r\n');w.writerow(FIELDS)
 for row in rows(obj):
  c=[dump(row.get(k)) for k in FIELDS]
  if any(len(x)>4096 for x in c):raise ValueError('cell exceeds 4096 encoded characters')
  w.writerow(c)
 return s.getvalue()
def read_rows(text):
 if len(text)>9_000_000:raise ValueError('CSV too large')
 it=csv.reader(io.StringIO(text,newline=''),strict=True)
 if tuple(next(it,[]))!=FIELDS:raise ValueError('unexpected columns')
 out=[]
 for row in it:
  if len(row)!=len(FIELDS) or len(out)>=151 or any(len(x)>4096 for x in row):raise ValueError('invalid shape')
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
