"""Exact descriptive affine fit and residual checks on supplied ordinary paired data."""
import sys,json,re,math
from fractions import Fraction as F
DEC=re.compile(r'-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,18})?\Z')
def need(c,m):
 if not c:raise ValueError(m)
def num(v):need(type(v) is str and DEC.fullmatch(v),'bounded decimal string');return F(v)
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate key');d[k]=v
 return d
def fit(a):
 need(type(a) is dict and set(a)=={'rows','tolerance'} and type(a['rows']) is list and 2<=len(a['rows'])<=500,'schema/row bound')
 tol=num(a['tolerance']);need(tol>=0,'negative tolerance');r=[]
 for row in a['rows']:
  need(type(row) is dict and set(row)=={'x','y','role'} and row['role'] in ('fit','check'),'row schema/role');r.append((num(row['x']),num(row['y']),row['role']))
 train=[(x,y) for x,y,role in r if role=='fit'];n=len(train);need(n>=2,'at least two fit rows')
 mx=sum(x for x,y in train)/n;my=sum(y for x,y in train)/n
 xx=sum((x-mx)**2 for x,y in train);need(xx>0,'constant fit x')
 xy=sum((x-mx)*(y-my) for x,y in train);m=xy/xx;b=my-m*mx
 rows=[];sse=F(0);count=0
 for i,(x,y,role) in enumerate(r):
  fitted=m*x+b;err=y-fitted
  if role=='fit':sse+=err*err
  else:count+=abs(err)<=tol
  rows.append(dict(index=i,role=role,x=str(x),y=str(y),fitted=str(fitted),residual=str(err),within_tolerance=abs(err)<=tol,outside_fit_range=x<min(t[0] for t in train) or x>max(t[0] for t in train)))
 f=[(float(x),float(y)) for x,y in train];fx=sum(x for x,y in f);fy=sum(y for x,y in f);den=n*sum(x*x for x,y in f)-fx*fx
 naive=(n*sum(x*y for x,y in f)-fx*fy)/den if den>0 else None
 return dict(slope=str(m),intercept=str(b),fit_count=n,check_count=len(r)-n,check_within_tolerance=count,fit_sse=str(sse),tolerance=str(tol),normal_residual_sum=str(sum(F(v['residual']) for v in rows if v['role']=='fit')),normal_x_residual_sum=str(sum(F(v['x'])*F(v['residual']) for v in rows if v['role']=='fit')),naive_float_slope=naive if naive is not None and math.isfinite(naive) else None,rows=rows,scope='Descriptive affine fit on supplied pairs; check rows excluded from fit; no predictive, physical or financial claim.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input bound');print(json.dumps(fit(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2,allow_nan=False))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
