"""Gap-aware ordinary curve coverage; never connect missing endpoints."""
import hashlib,sys,json,math,bisect
from pathlib import Path
from fractions import Fraction as F
PIN='3776966646359e6d92185182e18fc63fab16e939dede076e2287f6f5cac4f742'
if hashlib.sha256(Path(__file__).with_name('curve.py').read_bytes()).hexdigest()!=PIN:raise ValueError('curve source mismatch')
from curve import number,need,unique
def audit(a):
 need(type(a) is dict and set(a)=={'points','queries'},'schema')
 points,queries=a['points'],a['queries'];need(type(points) is list and 2<=len(points)<=128 and type(queries) is list and len(queries)<=256,'bounds')
 xs=[];ys=[];records=[]
 for p in points:
  need(type(p) is dict and {'x'}<=set(p)<={'x','y'},'point schema');x=number(p['x']);xs.append(x)
  v=p.get('y');y=None
  if 'y' not in p:state='absent'
  elif v is None:state='null'
  else:
   need(type(v) in (str,int,float,bool),'scalar required')
   if type(v) is float:need(math.isfinite(v),'finite')
   if type(v) is str:need(len(v)<=128,'text bound')
   if type(v) is str and not v.strip():state='blank'
   else:
    try:y=number(v);state='observed'
    except ValueError:state='invalid'
  row=dict(x_exact=str(x),state=state,y_exact=None if y is None else str(y))
  if 'y' in p:row['reported_y']=v
  records.append(row);ys.append(y)
 need(all(x<y for x,y in zip(xs,xs[1:])),'strict x order')
 segments=[];known=F(0);length=F(0);n=0
 for i in range(len(xs)-1):
  d=xs[i+1]-xs[i];valid=ys[i] is not None and ys[i+1] is not None;area=(ys[i]+ys[i+1])*d/2 if valid else None
  if valid:known+=area;length+=d;n+=1
  segments.append(dict(index=i,x0=str(xs[i]),x1=str(xs[i+1]),width=str(d),state='covered' if valid else 'gap',area_exact=None if area is None else str(area)))
 out=[]
 for s in queries:
  x=number(s);need(xs[0]<=x<=xs[-1],'no extrapolation')
  k=bisect.bisect_left(xs,x)
  if k<len(xs) and xs[k]==x:y=ys[k];state='observed_node' if y is not None else 'missing_node'
  elif ys[k-1] is None or ys[k] is None:y=None;state='gap'
  else:y=ys[k-1]+(x-xs[k-1])*(ys[k]-ys[k-1])/(xs[k]-xs[k-1]);state='interpolated'
  out.append(dict(query=s,state=state,value_exact=None if y is None else str(y)))
 span=xs[-1]-xs[0]
 return dict(points=records,segments=segments,queries=out,summary=dict(domain_width=str(span),covered_width=str(length),uncovered_width=str(span-length),coverage=str(length/span),covered_segments=n,known_area=str(known) if n else None,full_area=str(known) if length==span else None),scope='Observed endpoints only; gaps not imputed or bridged. Known signed area is partial unless coverage is one.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input bound');print(json.dumps(audit(json.loads(raw,object_pairs_hook=unique)),indent=2,sort_keys=True,allow_nan=False))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
