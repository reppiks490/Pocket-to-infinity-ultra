"""Canonical, inert typed CSV for abstract rounded-total coverage."""
import csv,io,json,sys
from sparse_total import evaluate,invalid_constant
FIELDS=('kind','id','detail','present','raw','state','display','places','mode','quantum','lower','upper','lower_closed','upper_closed','available')
META=('declared','observed','unavailable','complete','complete_compatible','scope')
STATES=('absent','null','blank','invalid','observed')
INTERVALS=('observed_total','reported_total','complete_intersection')
def dump(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def rows(obj):
 r=evaluate(obj)
 for k in META:yield dict(kind='summary',id=k,detail=r[k])
 for k in STATES:yield dict(kind='summary',id='state_'+k,detail=r['counts'][k])
 for k in INTERVALS:
  x=r[k];yield dict(kind='interval',id=k,available=x is not None,**(x or {}))
 for x in r['records']:
  yield dict(kind='record',id=x['id'],present=x['present'],raw=x['raw'],state=x['state'],available=x['label'] is not None,**(x['label'] or {}))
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
  if len(row)!=len(FIELDS) or len(out)>=78 or any(len(x)>4096 for x in row):raise ValueError('invalid shape')
  values=[json.loads(x,parse_constant=invalid_constant) for x in row]
  if [dump(x) for x in values]!=row:raise ValueError('noncanonical JSON cells')
  out.append(dict(zip(FIELDS,values)))
 if not 15<=len(out)<=78:raise ValueError('invalid row count')
 return out
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('bounded input')
  sys.stdout.buffer.write(export(json.loads(raw,parse_constant=invalid_constant)).encode())
 except (ValueError,UnicodeError,RecursionError,csv.Error) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
