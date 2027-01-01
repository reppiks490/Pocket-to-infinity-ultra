"""Canonical, inert typed CSV for abstract weighted range coverage."""
import csv,io,json,sys
from sparse_weighted import evaluate,invalid_constant
FIELDS=('kind','id','detail','present','raw','state','value_low','value_high','weight_low','weight_high','minimum','maximum','zero_total_possible','positive_total_possible','outward_minimum','outward_maximum','certified_display','available')
META=('declared','observed','unavailable','complete','complete_status','scope')
STATES=('absent','null','blank','invalid','observed')
def dump(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def rows(obj):
 r=evaluate(obj);d=r['observed_display']
 for k in META:yield dict(kind='summary',id=k,detail=r[k])
 for k in STATES:yield dict(kind='summary',id='state_'+k,detail=r['counts'][k])
 for k in ('places','mode','display_status'):yield dict(kind='summary',id=k,detail=d[k])
 for k in ('observed_range','complete_range'):
  v=r[k];p=d if v is not None else {}
  yield dict(kind='range',id=k,available=v is not None,**(v or {}),**{name:p.get(name) for name in ('outward_minimum','outward_maximum','certified_display')})
 for x in r['records']:
  yield dict(kind='record',id=x['id'],present=x['present'],raw=x['raw'],state=x['state'],available=x['parsed'] is not None,**(x['parsed'] or {}))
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
  if len(row)!=len(FIELDS) or len(out)>=80 or any(len(x)>4096 for x in row):raise ValueError('invalid shape')
  values=[json.loads(x,parse_constant=invalid_constant) for x in row]
  if [dump(x) for x in values]!=row:raise ValueError('noncanonical JSON cells')
  out.append(dict(zip(FIELDS,values)))
 if not 17<=len(out)<=80:raise ValueError('invalid row count')
 return out
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('bounded input')
  sys.stdout.buffer.write(export(json.loads(raw,parse_constant=invalid_constant)).encode())
 except (ValueError,UnicodeError,RecursionError,csv.Error) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
