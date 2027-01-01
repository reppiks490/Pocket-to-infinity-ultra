"""Literal typed abstract matrix rounding ledger, no formula execution."""
import csv,io,json,sys,hashlib
from pathlib import Path
from matrix_coverage import audit,need,unique
PIN='330d5965fd1ab363f97642bc98ee536a30af4bbca05b267fcd43f4e2acc73dcf'
FIELDS='kind row column state raw exact known rounded error target observed declared coverage status'.split()
def export(d):
 need(hashlib.sha256(Path(__file__).with_name('matrix_coverage.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 a=audit(d);out=io.StringIO(newline='');w=csv.DictWriter(out,FIELDS,lineterminator='\r\n',quoting=csv.QUOTE_ALL);w.writeheader();full=a['full'];feasible=full is not None and full['status']=='feasible'
 def rec(**x):w.writerow(x)
 rec(kind='summary',exact=a['exact_total'],known=a['known_total'],rounded=full['grand_total'] if feasible else '',target=str(sum(map(int,a['row_targets']))),observed=a['observed'],declared=a['declared'],coverage=a['coverage'],status=a['status'])
 for i,row in enumerate(a['cells']):
  for j,c in enumerate(row):
   raw='json:'+json.dumps(c['raw'],ensure_ascii=False,allow_nan=False) if 'raw'in c else ''
   rec(kind='cell',row=i,column=j,state=c['state'],raw=raw,exact=c.get('exact',''),rounded=full['rounded'][i][j] if feasible else '',error=full['errors'][i][j] if feasible else '',status=a['status'])
 for kind,values,targets in [('row_margin',a['row_coverage'],a['row_targets']),('column_margin',a['column_coverage'],a['column_targets'])]:
  for i,(s,t) in enumerate(zip(values,targets)):
   rec(kind=kind,row=i if kind=='row_margin'else '',column=i if kind=='column_margin'else '',exact=s['exact_total'],known=s['known_total'],rounded=t if feasible else '',target=t,observed=s['observed'],declared=s['declared'],coverage=s['coverage'],status=a['status'])
 return out.getvalue()
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');sys.stdout.buffer.write(export(json.loads(raw,object_pairs_hook=unique)).encode('utf8'))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
