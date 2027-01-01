"""Inert typed JSON cells over CRLF CSV for exact sparse difference coverage."""
import csv,io,json,sys
from sparse_diff import evaluate
FIELDS=('kind','id','order','start','end','start_id','end_id','source_state','raw_json','exact','rounded_exact','rounded_inputs_first','early_minus_exact','different_display','declared','known','unavailable','early_error_bound','different_display_count','detail')
def dump(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def rows(obj):
 r=evaluate(obj)
 for k in ('declared','observed','max_order','places','mode','total_cells','known_cells'):yield dict(kind='summary',id=k,detail=r[k])
 for k,v in r['states'].items():yield dict(kind='summary',id='source_'+k,detail=v)
 for lv in r['levels']:
  j=lv['order'];yield dict(kind='level',id=str(j),**{k:lv[k] for k in ('order','declared','known','unavailable','early_error_bound','different_display_count')})
  for c in lv['cells']:
   i=c['start'];v=dict(kind='cell',id=f'{j}:{i}',order=j,**c)
   if j==0:v['source_state']=r['records'][i]['state'];v['raw_json']=r['records'][i]['raw_json']
   yield v
def export(obj):
 s=io.StringIO(newline='');w=csv.writer(s,lineterminator='\r\n');w.writerow(FIELDS)
 for row in rows(obj):
  cells=[dump(row.get(k)) for k in FIELDS]
  if any(len(v)>4096 for v in cells):raise ValueError('cell exceeds 4096 encoded characters')
  w.writerow(cells)
 t=s.getvalue()
 if len(t)>2_000_000:raise ValueError('CSV too large')
 return t
def read_rows(text):
 if len(text)>2_000_000:raise ValueError('CSV too large')
 it=csv.reader(io.StringIO(text,newline=''),strict=True)
 if tuple(next(it,[]))!=FIELDS:raise ValueError('unexpected columns')
 out=[]
 for row in it:
  if len(row)!=len(FIELDS) or len(out)>=561 or any(len(x)>4096 for x in row):raise ValueError('invalid shape')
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
