"""Canonical literal typed CSV of synthetic capped allocation observations."""
import csv,io,hashlib,json,sys
from pathlib import Path
PINS={'capped_allocate.py':'daae3dcd71f6332344c65cb7593d4fabbf8056822310ad14b85bd826b6bcae42','allocation_observation.py':'18c1627861f9c74764b8d6952c026886a913f4b82e2b92aaf4415b0f02513d74'}
for name,h in PINS.items():
 if hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()!=h:raise ValueError('dependency mismatch')
from allocation_observation import audit
from capped_allocate import unique,need
HEADER=('kind','id','state','weight','minimum','maximum','ideal_exact','allocated','remainder_award','delivered_type','delivered_json','observed_delivered','shortfall','surplus','detail_value')
def canonical(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False)
def line(**k):return ['' if k.get(f) is None else str(k[f]).lower() if type(k[f]) is bool else str(k[f]) for f in HEADER]
def grid(a):
 r=audit(a);rows=[list(HEADER)]
 for k in ('total','allocated_total','minimum_total','maximum_total','policy','saturated','remainder_awards'):
  rows.append(line(kind='plan',id=k,detail_value='json:'+canonical(r['plan'][k])))
 for k,v in sorted(r['summary'].items()):rows.append(line(kind='summary',id=k,detail_value='json:'+canonical(v)))
 rows.append(line(kind='digest',detail_value='sha256:'+hashlib.sha256(canonical(r).encode()).hexdigest()))
 for p,o in zip(r['plan']['rows'],r['rows']):
  assert p['id']==o['id']
  v=o.get('observation',{}).get('delivered');typ='absent' if 'observation' not in o else 'missing' if 'delivered' not in o['observation'] else 'null' if v is None else {str:'text',bool:'boolean',int:'integer',float:'number'}[type(v)]
  rows.append(line(kind='item',id=p['id'],state=o['state'],weight=p['weight'],minimum=p['minimum'],maximum=p['maximum'],ideal_exact=p['ideal_exact'],allocated=p['allocated'],remainder_award=p['remainder_award'],delivered_type=typ,delivered_json='' if typ in ('absent','missing') else 'json:'+canonical(v),observed_delivered=o['observed_delivered'],shortfall=o['shortfall'],surplus=o['surplus']))
 return rows
def export(a):
 f=io.StringIO(newline='');csv.writer(f,lineterminator='\r\n').writerows(grid(a));return f.getvalue()
def verify(a,s):return type(s) is str and s==export(a)
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input bound')
  sys.stdout.buffer.write(export(json.loads(raw,object_pairs_hook=unique)).encode())
 except (ValueError,TypeError,RecursionError) as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)
