"""Typed sparse polygon ledger, exact text columns and canonical content digest."""
import hashlib,csv,io,json,sys
from pathlib import Path
PINS={'polygon.py':'bf03b935d3c7ed2f21c1b4f3c684bc38ad81497eef44caad34a150768a50acb0','polygon_coverage.py':'7f75fc5bfcdda58e8c5cf25936575d8971777b241046a7eb5ff92d241c639f3d'}
for p,h in PINS.items():
 if hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()!=h:raise ValueError('dependency mismatch')
from polygon_coverage import audit
from polygon import need,unique
HEADER=('kind','id','x_state','y_state','x_exact','y_exact','x_type','y_type','x_json','y_json','detail_value')
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False)
def line(**x):return ['' if x.get(k) is None else str(x[k]) for k in HEADER]
def exact(v):return None if v is None else 'exact:'+v
def value(raw,k):
 if k not in raw:return 'absent',None
 v=raw[k];return 'null' if v is None else {str:'text',bool:'boolean',int:'integer',float:'number'}[type(v)],'json:'+canon(v)
def grid(a):
 r=audit(a);rows=[list(HEADER)]
 for k in ('status','reason','declared_vertices','complete_vertices','observed_coordinates','vertex_coverage','coordinate_coverage','observed_axis_bounds'):
  rows.append(line(kind='summary',id=k,detail_value='json:'+canon(r[k])))
 for k in ('vertex_count','signed_area_exact','area_exact','orientation','centroid','bounds','float_naive_signed_area','float_naive_error_exact'):
  rows.append(line(kind='measurement',id=k,detail_value='json:'+canon((r['measurement'] or {}).get(k))))
 rows.append(line(kind='digest',detail_value='sha256:'+hashlib.sha256(canon(r).encode()).hexdigest()))
 for v in r['vertices']:
  xt,xj=value(v['reported'],'x');yt,yj=value(v['reported'],'y')
  rows.append(line(kind='vertex',id=v['index'],x_state=v['x_state'],y_state=v['y_state'],x_exact=exact(v['x_exact']),y_exact=exact(v['y_exact']),x_type=xt,y_type=yt,x_json=xj,y_json=yj))
 return rows
def export(a):
 f=io.StringIO(newline='');csv.writer(f,lineterminator='\r\n').writerows(grid(a));return f.getvalue()
def verify(a,s):return type(s) is str and s==export(a)
if __name__=='__main__':
 try:
  s=sys.stdin.read(500001);need(len(s)<=500000,'input bound');sys.stdout.buffer.write(export(json.loads(s,object_pairs_hook=unique)).encode())
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
