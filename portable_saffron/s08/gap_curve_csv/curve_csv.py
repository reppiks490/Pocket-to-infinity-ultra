"""Inert typed curve coverage CSV, exact decimal and rational text."""
import csv,io,json,hashlib,sys
from pathlib import Path
PINS={'curve.py':'3776966646359e6d92185182e18fc63fab16e939dede076e2287f6f5cac4f742','curve_gap.py':'f72482631c13660890c0d2c4254c02a907ffae59892631fa597df078cf626156'}
for n,h in PINS.items():
 if hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest()!=h:raise ValueError('dependency mismatch')
from curve_gap import audit
from curve import unique,need
HEADER=('kind','id','state','x0_exact','x1_exact','width_exact','value_exact','area_exact','reported_type','reported_json','detail_value')
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False)
def exact(x):return None if x is None else 'exact:'+x
def line(**x):return ['' if x.get(k) is None else str(x[k]) for k in HEADER]
def grid(a):
 r=audit(a);rows=[list(HEADER)]
 for k,v in sorted(r['summary'].items()):rows.append(line(kind='summary',id=k,detail_value='json:'+canon(v)))
 rows.append(line(kind='digest',detail_value='sha256:'+hashlib.sha256(canon(r).encode()).hexdigest()))
 for i,p in enumerate(r['points']):
  v=p.get('reported_y');t='absent' if 'reported_y' not in p else 'null' if v is None else {str:'text',bool:'boolean',int:'integer',float:'number'}[type(v)]
  rows.append(line(kind='point',id=i,state=p['state'],x0_exact=exact(p['x_exact']),value_exact=exact(p['y_exact']),reported_type=t,reported_json=None if t=='absent' else 'json:'+canon(v)))
 for s in r['segments']:rows.append(line(kind='segment',id=s['index'],state=s['state'],x0_exact=exact(s['x0']),x1_exact=exact(s['x1']),width_exact=exact(s['width']),area_exact=exact(s['area_exact'])))
 for i,q in enumerate(r['queries']):rows.append(line(kind='query',id=i,state=q['state'],x0_exact=exact(q['query']),value_exact=exact(q['value_exact'])))
 return rows
def export(a):
 f=io.StringIO(newline='');csv.writer(f,lineterminator='\r\n').writerows(grid(a));return f.getvalue()
def verify(a,s):return type(s) is str and s==export(a)
if __name__=='__main__':
 try:
  s=sys.stdin.read(500001);need(len(s)<=500000,'input bound');sys.stdout.buffer.write(export(json.loads(s,object_pairs_hook=unique)).encode())
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
