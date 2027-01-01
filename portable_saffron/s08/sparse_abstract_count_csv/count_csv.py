"""Canonical, inert typed CSV for abstract categorical count-label coverage."""
import csv,io,json,sys
from sparse_count import evaluate,invalid_constant
FIELDS=('kind','id','detail','present','raw','state','display','places','mode','minimum','maximum','possible_count_values','compatible','partition_minimum','partition_maximum','available')
META=('denominator','declared','observed','unavailable','impossible_labels','complete','observed_minimum_sum','observed_maximum_sum','complete_compatible','scope')
STATES=('absent','null','blank','invalid','observed')
def dump(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def rows(obj):
 r=evaluate(obj)
 for k in META:yield dict(kind='summary',id=k,detail=r[k])
 for k in STATES:yield dict(kind='summary',id='state_'+k,detail=r['counts'][k])
 part={x['id']:x for x in r['complete_partition']['categories']} if r['complete_partition'] else {}
 for x in r['records']:
  v=x['range'];l=v['label'] if v else {};p=part.get(x['id'],{})
  yield dict(kind='record',id=x['id'],present=x['present'],raw=x['raw'],state=x['state'],available=v is not None,**{k:l.get(k) for k in ('display','places','mode')},**{k:(v or {}).get(k) for k in ('minimum','maximum','possible_count_values','compatible')},partition_minimum=p.get('partition_minimum'),partition_maximum=p.get('partition_maximum'))
def export(obj):
 s=io.StringIO(newline='');writer=csv.writer(s,lineterminator='\r\n');writer.writerow(FIELDS)
 for row in rows(obj):
  cells=[dump(row.get(k)) for k in FIELDS]
  if any(len(x)>4096 for x in cells):raise ValueError('cell exceeds 4096 encoded characters')
  writer.writerow(cells)
 return s.getvalue()
def read_rows(text):
 if not isinstance(text,str) or len(text)>12_000_000:raise ValueError('CSV size')
 it=csv.reader(io.StringIO(text,newline=''),strict=True)
 if tuple(next(it,[]))!=FIELDS:raise ValueError('unexpected columns')
 out=[]
 for row in it:
  if len(row)!=len(FIELDS) or len(out)>=79 or any(len(x)>4096 for x in row):raise ValueError('invalid shape')
  values=[json.loads(x,parse_constant=invalid_constant) for x in row]
  if [dump(x) for x in values]!=row:raise ValueError('noncanonical JSON cells')
  out.append(dict(zip(FIELDS,values)))
 if not 16<=len(out)<=79:raise ValueError('invalid row count')
 return out
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('bounded input')
  sys.stdout.buffer.write(export(json.loads(raw,parse_constant=invalid_constant)).encode())
 except (ValueError,UnicodeError,RecursionError,csv.Error) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
