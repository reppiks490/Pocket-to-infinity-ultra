"""Literal typed equation evidence and exact derived solution/transform ledger."""
import csv,io,json,sys,hashlib
from pathlib import Path
from system_coverage import audit
from linear_system import need,unique
PINS={'linear_system.py':'be85cd349a0cadad6368a4c11a7d2692b7efceab3730e63847cd3cdf50ec77a5','system_coverage.py':'ac3ea314e03e508aa2108a033b9fee044c843a0b1da91936a391eea979966c06'}
HEADER=['kind','row','column','state','raw','exact','value']
def lit(v):return 'json:'+json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False)
def exact(v):return 'exact:'+str(v)
def export(d):
 for p,h in PINS.items():need(hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()==h,'dependency mismatch')
 a=audit(d);o=a['observed'] or {};buf=io.StringIO(newline='');w=csv.DictWriter(buf,fieldnames=HEADER,lineterminator='\r\n');w.writeheader()
 for k,v in [('full_status',a['full_status']),('columns',a['columns']),('complete_indices',a['complete_indices']),*a['coverage'].items(),('observed_status',o.get('status')),('rank',o.get('rank')),('free_columns',o.get('free_columns')),('source_digest',hashlib.sha256(lit(d).encode()).hexdigest())]:
  w.writerow(dict(kind='summary',row=k,value=lit(v)))
 for r in a['rows']:
  for j,v in enumerate(r['cells']+[r['rhs']]):
   row=dict(kind='cell',row=exact(r['index']),column=exact(j) if j<a['columns'] else 'rhs',state=v['state'])
   if 'raw'in v:row['raw']=lit(v['raw'])
   if 'exact'in v:row['exact']=exact(v['exact'])
   w.writerow(row)
 for kind,grid in [('reduced',o.get('reduced',[])),('transform',o.get('row_transform',[])),('nullspace',o.get('nullspace',[]))]:
  for i,r in enumerate(grid):
   for j,v in enumerate(r):
    col=exact(a['complete_indices'][j]) if kind=='transform' else ('rhs' if kind=='reduced' and j==a['columns'] else exact(j))
    w.writerow(dict(kind=kind,row=exact(i),column=col,state='derived',exact=exact(v)))
 for kind,vs in [('particular',o.get('particular')),('residual',o.get('residual')),('contradiction',(o.get('contradiction') or {}).get('weights'))]:
  if vs is not None:
   for i,v in enumerate(vs):w.writerow(dict(kind=kind,row=exact(i if kind=='particular' else a['complete_indices'][i]),state='derived',exact=exact(v)))
 return buf.getvalue()
def verify(d,b):
 need(type(b)is str and b==export(d),'exact CSV mismatch');return True
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input limit');sys.stdout.buffer.write(export(json.loads(raw,object_pairs_hook=unique)).encode())
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
