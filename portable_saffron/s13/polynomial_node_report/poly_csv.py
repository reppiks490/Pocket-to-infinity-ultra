"""Literal typed polynomial source/query ledger; no formula execution."""
import csv,io,json,sys,hashlib
from pathlib import Path
from poly_coverage import audit,need,unique,rational
PIN='90f6215a4d794590878a23f41a0f6ab8e41e26e7cc3b7192026ff9d40030fd5b'
FIELDS='kind scope index x_state x_raw x y_state y_raw y coefficient status metric metric_value'.split()
def export(d):
 need(hashlib.sha256(Path(__file__).with_name('poly_coverage.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 a=audit(d);out=io.StringIO(newline='');w=csv.DictWriter(out,FIELDS,lineterminator='\r\n',quoting=csv.QUOTE_ALL);w.writeheader()
 def rec(**x):w.writerow(x)
 def raw(s):return 'json:'+json.dumps(s['raw'],ensure_ascii=False,allow_nan=False) if 'raw'in s else ''
 rec(kind='status',status=a['status'])
 for k,v in a['coverage'].items():rec(kind='coverage',metric=k,metric_value=str(v))
 for r in a['rows']:
  x,y=r['x'],r['y'];rec(kind='source',index=r['index'],x_state=x['state'],x_raw=raw(x),x=x.get('exact',''),y_state=y['state'],y_raw=raw(y),y=y.get('exact',''),status='complete' if r['complete'] else 'incomplete')
 k=a['known'];scope='complete' if a['full'] is not None else 'known_subset' if k else 'unavailable'
 if k:
  rec(kind='summary',scope=scope,metric='degree',metric_value=k['degree']);rec(kind='summary',scope=scope,metric='float_x_collision',metric_value=str(k['float_x_collision']))
  for i,(node,c) in enumerate(zip(k['nodes'],k['coefficients'])):rec(kind='coefficient',scope=scope,index=i,x=node['x'],y=node['y'],coefficient=c)
 for i,v in enumerate(d['queries']):
  q=k['queries'][i] if k else None;rec(kind='query',scope=scope,index=i,x_state='observed',x_raw='json:'+json.dumps(v,ensure_ascii=False),x=str(rational(v)),y=q['y'] if q and q['y'] is not None else '',status=q['status'] if q else 'unavailable')
 return out.getvalue()
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');sys.stdout.buffer.write(export(json.loads(raw,object_pairs_hook=unique)).encode('utf8'))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
