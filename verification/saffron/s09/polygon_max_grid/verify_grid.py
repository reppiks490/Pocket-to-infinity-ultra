import hashlib,json,csv,io
from pathlib import Path
from fractions import Fraction as F
pins={'polygon.py':'bf03b935d3c7ed2f21c1b4f3c684bc38ad81497eef44caad34a150768a50acb0','polygon_coverage.py':'7f75fc5bfcdda58e8c5cf25936575d8971777b241046a7eb5ff92d241c639f3d','polygon_csv.py':'0fa6fc116f4a11ae59fb9a76e5fe40df2dad313450d14a1f856af1ba2fa60c14'}
for p,h in pins.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
from polygon_csv import export,verify
from polygon import measure
points=[];truth=[];coord=vertices=0
for i in range(128):
 p={}
 for j,k in enumerate(('x','y')):
  n=(i+j)%8
  if n==0:state='absent';typ='absent';raw=''
  else:
   v=[None,' ',False,-0.0,'雪,e\u0301🙂\r\n"x"',str(i),str(-i)][n-1];p[k]=v
   state=['null','blank','invalid','invalid','invalid','observed','observed'][n-1];typ={type(None):'null',str:'text',bool:'boolean',float:'number'}[type(v)];raw='json:'+json.dumps(v,ensure_ascii=True,separators=(',',':'))
  truth.append((state,typ,raw));coord+=state=='observed'
 vertices+=all(truth[-k][0]=='observed' for k in (1,2));points.append(p)
a=dict(points=points);s=export(a);rows=list(csv.DictReader(io.StringIO(s,newline='')));v=[r for r in rows if r['kind']=='vertex']
assert len(v)==128 and len(rows)==145 and len(rows[0])==11
for i,r in enumerate(v):
 assert r['id']==str(i)
 for j,k in enumerate(('x','y')):
  assert (r[k+'_state'],r[k+'_type'],r[k+'_json'])==truth[2*i+j]
summary={r['id']:json.loads(r['detail_value'][5:]) for r in rows if r['kind']=='summary'}
assert summary['observed_coordinates']==coord and summary['complete_vertices']==vertices and summary['coordinate_coverage']==str(F(coord,256)) and summary['vertex_coverage']==str(F(vertices,128))
assert all(r['detail_value']=='json:null' for r in rows if r['kind']=='measurement')
assert not verify(a,s.replace('json:-0.0','json:0.0',1)) and not verify(a,s.replace('\r\n','\n'))
assert export(a)==s
# A 128-point rectangle, 32 vertices on each side (implicit closure).
pts=[(i,0) for i in range(32)]+[(32,i) for i in range(32)]+[(32-i,32) for i in range(32)]+[(0,32-i) for i in range(32)]
req=dict(points=[dict(x=str(x),y=str(y)) for x,y in pts]);m=measure(req);assert m['area_exact']=='1024' and m['centroid']==dict(x='16',y='16')
req['points'].reverse();assert measure(req)['signed_area_exact']=='-1024'
print(json.dumps(dict(pins=pins,data_rows=len(rows),columns=11,grid_cells=len(rows)*11,typed_axis_triples=256,observed_coordinates=coord,complete_vertices=vertices,bytes=len(s.encode()),sha256=hashlib.sha256(s.encode()).hexdigest(),valid_128_area='1024',valid_128_centroid=['16','16'],reverse_signed_area='-1024',altered_bytes=2),indent=2,sort_keys=True))
