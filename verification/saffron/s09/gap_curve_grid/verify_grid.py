"""Maximum curve ledger readback against independent linear data and explicit gap mask."""
import hashlib,json,csv,io
from pathlib import Path
from fractions import Fraction as F
pins={'curve.py':'3776966646359e6d92185182e18fc63fab16e939dede076e2287f6f5cac4f742','curve_gap.py':'f72482631c13660890c0d2c4254c02a907ffae59892631fa597df078cf626156','curve_csv.py':'9995ef3fdb03b38107ce843e1a2832c0c4f603adac843e7afaf8ad244e486085'}
for p,h in pins.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
from curve_csv import export,verify
points=[];truth=[];valid=[]
for i in range(128):
 p=dict(x=str(i));k=i%8
 if k==0:t='absent';state='absent';raw=''
 else:
  v=[None,' ',False,-0.0,'雪,e\u0301🙂\r\n\"x\"',str(2*i-100),str(2*i-100)][k-1]
  p['y']=v;t={type(None):'null',str:'text',bool:'boolean',float:'number'}[type(v)];raw='json:'+json.dumps(v,ensure_ascii=True,separators=(',',':'));state=['null','blank','invalid','invalid','invalid','observed','observed'][k-1]
 points.append(p);truth.append((state,t,raw));valid.append(state=='observed')
queries=[str(i) for i in range(128)]+[str(i)+'.5' for i in range(127)]+['127']
a=dict(points=points,queries=queries);s=export(a)
rows=list(csv.DictReader(io.StringIO(s,newline='')))
p=[r for r in rows if r['kind']=='point'];seg=[r for r in rows if r['kind']=='segment'];q=[r for r in rows if r['kind']=='query']
assert len(p)==128 and len(seg)==127 and len(q)==256 and len(rows[0])==11
for i,r in enumerate(p):
 assert (r['state'],r['reported_type'],r['reported_json'])==truth[i] and r['x0_exact']=='exact:'+str(i)
 assert r['value_exact']==('exact:'+str(2*i-100) if valid[i] else '')
area=F(0);covered=0
for i,r in enumerate(seg):
 ok=valid[i] and valid[i+1];expected=2*i-99
 assert r['state']==('covered' if ok else 'gap') and r['area_exact']==('exact:'+str(expected) if ok else '')
 if ok:area+=expected;covered+=1
for r,x in zip(q,queries):
 v=F(x);i=int(v);ok=valid[i] if v.denominator==1 else valid[i] and valid[i+1]
 assert r['value_exact']==('exact:'+str(2*v-100) if ok else '')
summary={r['id']:json.loads(r['detail_value'][5:]) for r in rows if r['kind']=='summary'}
assert summary['known_area']==str(area) and summary['coverage']==str(F(covered,127)) and summary['full_area'] is None
assert not verify(a,s.replace('json:-0.0','json:0.0',1));assert not verify(a,s.replace('\r\n','\n'))
assert export(a)==s
print(json.dumps(dict(pins=pins,points=len(p),segments=len(seg),queries=len(q),data_rows=len(rows),columns=11,grid_cells=len(rows)*11,covered=covered,summary=summary,bytes=len(s.encode()),sha256=hashlib.sha256(s.encode()).hexdigest(),signed_zero_preserved=True,changed_bytes=2),indent=2,sort_keys=True))
