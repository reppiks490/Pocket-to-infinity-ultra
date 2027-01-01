"""Exact piecewise linear ordinary data, local floating arithmetic diagnostics."""
import re,json,sys,math,bisect
from fractions import Fraction as F
DEC=re.compile(r'-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,18})?\Z')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def number(x):
 need(type(x) is str and DEC.fullmatch(x),'bounded decimal string required');return F(x)
def analyze(a):
 need(type(a) is dict and set(a)=={'points','queries'},'schema')
 points,queries=a['points'],a['queries'];need(type(points) is list and 2<=len(points)<=128 and type(queries) is list and len(queries)<=256,'bounds')
 xy=[]
 for p in points:
  need(type(p) is dict and set(p)=={'x','y'},'point schema');xy.append((number(p['x']),number(p['y'])))
 xs=[q[0] for q in xy];need(all(a<b for a,b in zip(xs,xs[1:])),'strict x order')
 results=[]
 for s in queries:
  q=number(s);need(xs[0]<=q<=xs[-1],'no extrapolation')
  i=min(bisect.bisect_right(xs,q)-1,len(xs)-2);(x0,y0),(x1,y1)=xy[i:i+2];t=(q-x0)/(x1-x0);y=y0+t*(y1-y0)
  fx0,fx1,fq,fy0,fy1=map(float,[x0,x1,q,y0,y1])
  if fx1==fx0:state='collapsed_x';approx=None;err=None
  else:
   approx=fy0+(fq-fx0)/(fx1-fx0)*(fy1-fy0)
   if not math.isfinite(approx):state='nonfinite';approx=None;err=None
   else:
    err=F(approx)-y;state='exact' if not err else 'inexact'
  results.append(dict(query=s,segment=i,value_exact=str(y),float_state=state,float_value=approx,float_error_exact=None if err is None else str(err)))
 area=sum(((y0+y1)*(x1-x0)/2 for (x0,y0),(x1,y1) in zip(xy,xy[1:])),F(0))
 return dict(queries=results,area_exact=str(area),point_count=len(xy),scope='Piecewise-linear interpolation and signed trapezoid area over declared coordinates; no inference beyond domain, no measured physical accuracy.')
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate key');d[k]=v
 return d
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input limit')
  print(json.dumps(analyze(json.loads(raw,object_pairs_hook=unique)),indent=2,sort_keys=True,allow_nan=False))
 except (ValueError,TypeError,RecursionError) as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)
