"""Exact bounded simple planar polygon; ordinary synthetic design coordinates only."""
import json,sys,re
from fractions import Fraction as F
DEC=re.compile(r'-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,18})?\Z')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def num(s):need(type(s) is str and DEC.fullmatch(s),'decimal string');return F(s)
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def within(a,b,c):return min(a[0],b[0])<=c[0]<=max(a[0],b[0]) and min(a[1],b[1])<=c[1]<=max(a[1],b[1])
def intersects(a,b,c,d):
 o1,o2,o3,o4=cross(a,b,c),cross(a,b,d),cross(c,d,a),cross(c,d,b)
 return o1*o2<0 and o3*o4<0 or o1==0 and within(a,b,c) or o2==0 and within(a,b,d) or o3==0 and within(c,d,a) or o4==0 and within(c,d,b)
def measure(a):
 need(type(a) is dict and set(a)=={'points'} and type(a['points']) is list and 3<=len(a['points'])<=128,'schema or point limit')
 pts=[]
 for p in a['points']:
  need(type(p) is dict and set(p)=={'x','y'},'point schema');pts.append((num(p['x']),num(p['y'])))
 n=len(pts);need(len(set(pts))==n,'duplicate vertex; closure is implicit')
 for i in range(n):
  u,v,w=pts[i-1],pts[i],pts[(i+1)%n]
  if cross(u,v,w)==0:need((v[0]-u[0])*(w[0]-v[0])+(v[1]-u[1])*(w[1]-v[1])>0,'adjacent overlap')
 edges=list(zip(pts,pts[1:]+pts[:1]))
 for i,(a0,a1) in enumerate(edges):
  for j in range(i+1,n):
   if j==i+1 or (i==0 and j==n-1):continue
   need(not intersects(a0,a1,*edges[j]),'nonadjacent intersection or touch')
 # Translate before shoelace to emphasize local shape and preserve exact offsets.
 x0,y0=pts[0];local=[(x-x0,y-y0) for x,y in pts];terms=[(x*v-u*y,x+u,y+v) for (x,y),(u,v) in zip(local,local[1:]+local[:1])]
 twice=sum((t[0] for t in terms),F(0));need(twice!=0,'zero area')
 cx=x0+sum((c*x for c,x,y in terms),F(0))/(3*twice);cy=y0+sum((c*y for c,x,y in terms),F(0))/(3*twice)
 area=twice/2
 fp=[(float(x),float(y)) for x,y in pts]
 naive=sum(x*v-u*y for (x,y),(u,v) in zip(fp,fp[1:]+fp[:1]))/2
 return dict(vertex_count=n,signed_area_exact=str(area),area_exact=str(abs(area)),orientation='counterclockwise' if area>0 else 'clockwise',centroid=dict(x=str(cx),y=str(cy)),bounds=dict(x_min=str(min(x for x,y in pts)),x_max=str(max(x for x,y in pts)),y_min=str(min(y for x,y in pts)),y_max=str(max(y for x,y in pts))),float_naive_signed_area=naive,float_naive_error_exact=str(F(naive)-area),scope='Simple planar ring, implicit closure, abstract coordinates, no geographic projection or physical authority.')
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate key');d[k]=v
 return d
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input bound');print(json.dumps(measure(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2,allow_nan=False))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
