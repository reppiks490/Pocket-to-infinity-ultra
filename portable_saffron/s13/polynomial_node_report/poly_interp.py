"""Exact bounded Newton interpolation of abstract supplied nodes; no extrapolation."""
import re,json,sys
from fractions import Fraction as F
R=re.compile(r'-?(?:0|[1-9][0-9]{0,23})(?:/[1-9][0-9]{0,23})?\Z')
def need(c,m):
 if not c:raise ValueError(m)
def rational(v):need(type(v)is str and R.fullmatch(v),'bounded rational string');return F(v)
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate key');d[k]=v
 return d
def evaluate(xs,cs,x):
 y=cs[-1]
 for i in range(len(cs)-2,-1,-1):y=y*(x-xs[i])+cs[i]
 return y
def interpolate(d):
 need(type(d)is dict and set(d)=={'points','queries'},'schema');p,q=d['points'],d['queries'];need(type(p)is list and 2<=len(p)<=12 and type(q)is list and len(q)<=64,'bounds')
 nodes=[]
 for a in p:
  need(type(a)is dict and set(a)=={'x','y'},'point schema');nodes.append((rational(a['x']),rational(a['y'])))
 nodes.sort();xs,ys=map(list,zip(*nodes));need(len(set(xs))==len(xs),'duplicate abscissa');cs=ys[:]
 for j in range(1,len(xs)):
  for i in range(len(xs)-1,j-1,-1):cs[i]=(cs[i]-cs[i-1])/(xs[i]-xs[i-j])
 need(all(evaluate(xs,cs,x)==y for x,y in nodes),'node residual invariant')
 result=[]
 for raw in q:
  x=rational(raw);inside=xs[0]<=x<=xs[-1];result.append(dict(x=str(x),y=str(evaluate(xs,cs,x)) if inside else None,status='node' if x in xs else 'interpolated' if inside else 'outside_declared_nodes'))
 return dict(nodes=[dict(x=str(x),y=str(y)) for x,y in nodes],coefficients=list(map(str,cs)),degree=max([0]+[i for i,c in enumerate(cs) if c]),queries=result,float_x_collision=len(set(map(float,xs)))!=len(xs),scope='Exact polynomial through declared abstract nodes only; no extrapolation, prediction, physical-model or causal claim.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(interpolate(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
