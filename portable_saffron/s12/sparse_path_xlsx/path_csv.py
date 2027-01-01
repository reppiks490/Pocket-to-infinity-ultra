"""Literal CSV for sparse path evidence; separate coordinate, edge and summary rows."""
import csv,io,hashlib,json,sys
from pathlib import Path
from path_coverage import audit
from length_bounds import need,unique
PINS={'path_coverage.py':'c03313d6abc38c223ae324ec0de1c844ac77542fa2e7ecc5274ac1465736a6b6','length_bounds.py':'c13667eca1fe83e6a1d875f73a9b9e7eee73fc9cfbb5a18764e652359964a58a'}
HEADER=['kind','id','start','end','state','x_state','x_raw','x_exact','y_state','y_raw','y_exact','lower','upper','squared_length','value']
def literal(v):return 'json:'+json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def exact(v):return 'exact:'+str(v)
def export(d):
 for p,h in PINS.items():need(hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()==h,'dependency mismatch')
 a=audit(d);buf=io.StringIO(newline='');w=csv.DictWriter(buf,fieldnames=HEADER,lineterminator='\r\n');w.writeheader()
 for key,val in [('closed',a['closed']),('digits',a['digits']),*a['coverage'].items(),('known_length',a['known_length']),('complete_length',a['complete_length']),('source_digest',hashlib.sha256(literal(d).encode()).hexdigest())]:
  w.writerow(dict(kind='summary',id=key,value=literal(val)))
 for i,p in enumerate(a['points']):
  row=dict(kind='vertex',id=exact(i))
  for axis in ('x','y'):
   v=p[axis];row[axis+'_state']=v['state']
   if 'raw'in v:row[axis+'_raw']=literal(v['raw'])
   if 'exact'in v:row[axis+'_exact']=exact(v['exact'])
  w.writerow(row)
 for i,s in enumerate(a['segments']):
  row=dict(kind='segment',id=exact(i),start=exact(s['start']),end=exact(s['end']),state=s['status'])
  for key in ('lower','upper','squared_length'):
   if key in s:row[key]=exact(s[key])
  w.writerow(row)
 return buf.getvalue()
def verify(d,b):
 need(type(b) is str and b==export(d),'exact CSV mismatch');return True
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input limit');sys.stdout.buffer.write(export(json.loads(raw,object_pairs_hook=unique)).encode())
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
