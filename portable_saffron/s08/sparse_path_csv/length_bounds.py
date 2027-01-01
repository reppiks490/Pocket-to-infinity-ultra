"""Certified length bounds for a bounded ordinary planar path."""
import sys,json,re,math
from fractions import Fraction as F
DEC=re.compile(r'-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,18})?\Z')
def need(c,m):
 if not c:raise ValueError(m)
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate key');d[k]=v
 return d
def number(v):
 need(type(v) is str and DEC.fullmatch(v),'decimal coordinate');return F(v)
def measure(d):
 need(type(d) is dict and set(d)=={'points','closed','digits'},'schema')
 p,c,k=d['points'],d['closed'],d['digits'];need(type(p) is list and type(c) is bool and type(k) is int and 0<=k<=18 and (3 if c else 2)<=len(p)<=128,'bounds')
 pts=[]
 for x in p:
  need(type(x) is dict and set(x)=={'x','y'},'point schema');pts.append((number(x['x']),number(x['y'])))
 edges=list(zip(pts,pts[1:]+(pts[:1] if c else [])))
 # Extra three guard digits bound accumulated uncertainty by n/1000 of requested quantum.
 scale=10**(k+3);lo=hi=0;rows=[];naive=0.0
 for a,b in edges:
  q=(b[0]-a[0])**2+(b[1]-a[1])**2;need(q>0,'zero edge')
  t=q*scale*scale;floor=math.isqrt(t.numerator//t.denominator)
  top=floor if floor*floor==t else floor+1
  lo+=floor;hi+=top;rows.append(dict(squared_length=str(q),lower=str(F(floor,scale)),upper=str(F(top,scale))))
  naive+=math.hypot(float(b[0])-float(a[0]),float(b[1])-float(a[1]))
 return dict(lower=str(F(lo,scale)),upper=str(F(hi,scale)),width=str(F(hi-lo,scale)),digits=k,edges=rows,naive_float=naive,scope='Abstract planar path length, not geographic or physical measurement; no topology claim.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input limit');print(json.dumps(measure(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2,allow_nan=False))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
