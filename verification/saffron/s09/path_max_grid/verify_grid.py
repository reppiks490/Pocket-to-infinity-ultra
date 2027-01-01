from pathlib import Path
import csv,io,json,hashlib
PINS={'length_bounds.py':'c13667eca1fe83e6a1d875f73a9b9e7eee73fc9cfbb5a18764e652359964a58a','path_coverage.py':'c03313d6abc38c223ae324ec0de1c844ac77542fa2e7ecc5274ac1465736a6b6','path_csv.py':'565714e5c70e7f0666f283e40c8986deae7e81a44d032204e1238738bc73b254'}
for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
from path_csv import export,verify
d=dict(closed=True,digits=18,points=[])
for i in range(128):
 if i%4<2:p=dict(x=str(i*3),y=str(i*4))
 elif i%4==2:p=dict(x='🐍'*128+',\r\n=raw',y=None)
 else:p=dict(y=-0.0)
 d['points'].append(p)
b=export(d);assert export(d)==b and verify(d,b)
grid=list(csv.reader(io.StringIO(b,newline=''),strict=True));assert len(grid)==269 and all(len(r)==15 for r in grid)
assert grid[0]==['kind','id','start','end','state','x_state','x_raw','x_exact','y_state','y_raw','y_exact','lower','upper','squared_length','value']
rows=[dict(zip(grid[0],r)) for r in grid[1:]];summary={r['id']:json.loads(r['value'][5:]) for r in rows if r['kind']=='summary'}
vertex=[r for r in rows if r['kind']=='vertex'];seg=[r for r in rows if r['kind']=='segment'];assert len(vertex)==len(seg)==128
for i,(p,r,s) in enumerate(zip(d['points'],vertex,seg)):
 assert r['id']==s['id']==f'exact:{i}' and s['start']==f'exact:{i}' and s['end']==f'exact:{(i+1)%128}'
 for a in ('x','y'):
  raw=r[a+'_raw'];assert raw=='' if a not in p else json.loads(raw[5:])==p[a]
  state= 'observed' if i%4<2 else ('invalid' if i%4==2 and a=='x' or i%4==3 and a=='y' else 'null' if i%4==2 else 'absent')
  assert r[a+'_state']==state
  if i%4==3 and a=='y':assert raw=='json:-0.0'
 if i%4==0:assert (s['state'],s['lower'],s['upper'],s['squared_length'])==('measured','exact:5','exact:5','exact:25')
 else:assert s['state']=='unavailable' and s['lower']==s['upper']==s['squared_length']==''
assert summary['measured_segments']==32 and summary['observed_coordinates']==128 and summary['vertices']=='1/2' and summary['segments']=='1/4'
assert summary['known_length']==dict(lower='160',upper='160',width='0') and summary['complete_length'] is None
for bad in (b.replace('exact:25','exact:24',1),b.replace('\r\n','\n')):
 try:verify(d,bad)
 except ValueError:pass
 else:raise AssertionError('unchanged acceptance')
print(json.dumps(dict(pins=PINS,data_rows=len(rows),columns=15,cells=len(rows)*15,vertices=128,segments=128,coordinate_fields=256,measured_segments=32,observed_coordinates=128,known_length='160',complete_length=None,sha256=hashlib.sha256(b.encode()).hexdigest(),bytes=len(b.encode()),altered_bytes=2,deterministic=True,scope='Synthetic literal CSV, no actual Office or host.'),sort_keys=True,indent=2))
