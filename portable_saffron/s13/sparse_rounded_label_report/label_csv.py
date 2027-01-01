"""Canonical typed JSON CSV for sparse exact rounded-label compatibility."""
import csv,io,json,sys
from sparse_labels import evaluate
FIELDS=('kind','id','state','raw_json','display','places','mode','quantum','lower','upper','lower_closed','upper_closed','lower_binding','upper_binding','detail')
def dump(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def rows(obj):
 r=evaluate(obj);s=r['observed_intersection']
 for k in ('declared','observed','unavailable','complete','complete_status','assumption'):yield dict(kind='summary',id=k,detail=r[k])
 for k,v in r['states'].items():yield dict(kind='summary',id='state_'+k,detail=v)
 for k in ('status','lower','upper','lower_closed','upper_closed'):yield dict(kind='summary',id='observed_'+k,detail=s[k])
 for x in r['records']:
  p=x['preimage'];i=x['id'];row=dict(kind='record',id=i,state=x['state'],raw_json=x['raw_json'])
  if p is not None:
   row.update(p);row.update(lower_binding=i in s['lower_binding_ids'],upper_binding=i in s['upper_binding_ids'])
  yield row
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
  if len(row)!=len(FIELDS) or len(out)>=80 or any(len(x)>4096 for x in row):raise ValueError('invalid shape')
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
