from pathlib import Path
from fractions import Fraction as F
import csv,io,json,hashlib
PINS={'affine_fit.py':'291b144acef20893735d80d93bff21f99bd774dbda2672e76f265d1fb0a7bfef','fit_coverage.py':'c4d286768504ffe32c8f7e55ddb9b00aa8aca1f0047e305abcffdd562b9ba159','fit_csv.py':'6739439f67bfb2bae0b5d291ffc9b4570078bb2bd354b5ee1f5c7c7faa54d73e'}
for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
from fit_csv import export,verify
d=dict(rows=[],tolerance='0.1');offset=10**18
for i in range(500):
 if i%4==0:p=dict(role='fit',x=str(offset+i),y=str(2*i+1))
 elif i%4==1:p=dict(role='check',x=str(offset+i),y=str(2*i+1)+('.1' if i%8==1 else '.2'))
 elif i%4==2:p=dict(role='fit',x='🐍'*128+',\r\n=raw',y=None)
 else:p=dict(role='check',y=-0.0)
 d['rows'].append(p)
b=export(d);assert b==export(d) and verify(d,b)
grid=list(csv.reader(io.StringIO(b,newline=''),strict=True));assert len(grid)==522 and all(len(r)==15 for r in grid)
assert grid[0]==['kind','id','role','status','x_state','x_raw','x_exact','y_state','y_raw','y_exact','fitted','residual','within_tolerance','outside_fit_range','value']
rows=[dict(zip(grid[0],r)) for r in grid[1:]];summary={r['id']:json.loads(r['value'][5:]) for r in rows if r['kind']=='summary'};pairs=[r for r in rows if r['kind']=='pair'];assert len(pairs)==500
pass_count=0
for i,(p,r) in enumerate(zip(d['rows'],pairs)):
 assert r['id']==f'exact:{i}' and r['role']==p['role']
 for a in ('x','y'):
  raw=r[a+'_raw'];assert raw=='' if a not in p else json.loads(raw[5:])==p[a]
  if i%4==3 and a=='y':assert raw=='json:-0.0'
 if i%4<2:
  assert r['status']=='included' and r['x_exact']==f'exact:{offset+i}' and r['fitted']==f'exact:{2*i+1}'
  e=F(p['y'])-(2*i+1);assert r['residual']=='exact:'+str(e)
  passed=abs(e)<=F(1,10);assert json.loads(r['within_tolerance'][5:])==passed
  assert json.loads(r['outside_fit_range'][5:])==(i==497)
  if i%4==1:pass_count+=passed
 else:
  assert r['status']=='incomplete' and r['fitted']==r['residual']==r['within_tolerance']==r['outside_fit_range']==''
  assert r['x_state']==('invalid' if i%4==2 else 'absent')
  assert r['y_state']==('null' if i%4==2 else 'invalid')
assert summary['fit_declared']==summary['check_declared']==250
assert summary['fit_complete_pairs']==summary['check_complete_pairs']==125
assert summary['slope']=='2' and summary['fit_sse']=='0' and summary['check_within_tolerance']==pass_count==63
for bad in (b.replace('exact:1/10','exact:1/9',1),b.replace('\r\n','\n')):
 try:verify(d,bad)
 except ValueError:pass
 else:raise AssertionError('changed bytes accepted')
try:export(dict(rows=d['rows']+[d['rows'][0]],tolerance='0.1'))
except ValueError:pass
else:raise AssertionError('501 rows accepted')
print(json.dumps(dict(pins=PINS,data_rows=len(rows),columns=15,cells=len(rows)*15,declared_pairs=500,fit_pairs=125,check_pairs=125,exact_pass_checks=pass_count,excluded_pairs=250,bytes=len(b.encode()),sha256=hashlib.sha256(b.encode()).hexdigest(),altered_bytes=2,over_limit_refused=True,deterministic=True,scope='Synthetic typed CSV; no actual Office or host.'),sort_keys=True,indent=2))
