"""Exact union and multiplicity area of abstract axis-aligned rectangles."""
import json,sys,re
from fractions import Fraction as F
R=re.compile(r'-?(?:0|[1-9][0-9]{0,23})(?:/[1-9][0-9]{0,23})?\Z');ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,31}\Z')
def need(c,m):
 if not c:raise ValueError(m)
def rational(v):need(type(v)is str and R.fullmatch(v),'bounded rational string');return F(v)
def ident(v):need(type(v)is str and ID.fullmatch(v),'bounded id');return v
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate key');d[k]=v
 return d
def measure(d):
 need(type(d)is dict and set(d)=={'rectangles'},'schema');a=d['rectangles'];need(type(a)is list and 1<=len(a)<=32,'rectangle bound')
 rect=[];ids=set();rows=[]
 for r in a:
  need(type(r)is dict and set(r)=={'id','x0','y0','x1','y1'},'rectangle schema');i=ident(r['id']);need(i not in ids,'duplicate id');ids.add(i);x,y,X,Y=[rational(r[k])for k in ('x0','y0','x1','y1')];need(x<X and y<Y,'positive ordered extents');rect.append((x,y,X,Y));rows.append(dict(id=i,x0=str(x),y0=str(y),x1=str(X),y1=str(Y),area=str((X-x)*(Y-y))))
 xs=sorted({v for x,y,X,Y in rect for v in (x,X)});ys=sorted({v for x,y,X,Y in rect for v in (y,Y)});by=[F(0)]*(len(rect)+1)
 for x,X in zip(xs,xs[1:]):
  for y,Y in zip(ys,ys[1:]):
   k=sum(a<=x and X<=c and b<=y and Y<=d for a,b,c,d in rect);by[k]+=(X-x)*(Y-y)
 union=sum(by[1:]);over=sum(by[2:]);total=sum(i*v for i,v in enumerate(by));box=(xs[-1]-xs[0])*(ys[-1]-ys[0]);need(sum(by)==box and total==sum(F(r['area'])for r in rows),'conservation')
 return dict(rectangles=rows,union_area=str(union),overlap_area=str(over),sum_area=str(total),bounding_box=dict(x0=str(xs[0]),y0=str(ys[0]),x1=str(xs[-1]),y1=str(ys[-1]),area=str(box)),uncovered_box_area=str(by[0]),depth_areas=[dict(depth=i,area=str(v))for i,v in enumerate(by)],max_depth=max(i for i,v in enumerate(by)if v),float_endpoint_collision=len(set(map(float,xs)))<len(xs)or len(set(map(float,ys)))<len(ys),scope='Abstract half-open rectangles, area within bounding box only; no physical dimensions, engineering or mapping claim.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(measure(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
