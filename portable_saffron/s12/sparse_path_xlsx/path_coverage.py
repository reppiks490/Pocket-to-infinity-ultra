"""Explicit sparse planar path segment coverage; no bridging or imputation."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction as F
from length_bounds import measure,number,need,unique
PIN='c13667eca1fe83e6a1d875f73a9b9e7eee73fc9cfbb5a18764e652359964a58a'
def state(p,key):
 if key not in p:return dict(state='absent')
 v=p[key]
 if v is None:return dict(state='null',raw=v)
 if type(v) is str and not v.strip():return dict(state='blank',raw=v)
 try:q=number(v)
 except ValueError:return dict(state='invalid',raw=v)
 return dict(state='observed',raw=v,exact=str(q))
def audit(d):
 need(hashlib.sha256(Path(__file__).with_name('length_bounds.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 need(type(d) is dict and set(d)=={'points','closed','digits'},'schema')
 p,c,k=d['points'],d['closed'],d['digits'];need(type(p) is list and type(c) is bool and type(k) is int and 0<=k<=18 and (3 if c else 2)<=len(p)<=128,'bounds')
 pts=[]
 for row in p:
  need(type(row) is dict and set(row)<={'x','y'},'point schema');pts.append({a:state(row,a) for a in ('x','y')})
 valid=[all(v['state']=='observed' for v in row.values()) for row in pts]
 seg=[];lo=hi=F(0)
 for i in range(len(p) if c else len(p)-1):
  j=(i+1)%len(p);e=dict(start=i,end=j)
  if not(valid[i] and valid[j]):e['status']='unavailable'
  elif all(pts[i][a]['exact']==pts[j][a]['exact'] for a in ('x','y')):e['status']='invalid_zero_edge'
  else:
   r=measure(dict(points=[p[i],p[j]],closed=False,digits=k));e.update(status='measured',lower=r['lower'],upper=r['upper'],squared_length=r['edges'][0]['squared_length']);lo+=F(e['lower']);hi+=F(e['upper'])
  seg.append(e)
 seen=sum(v['state']=='observed' for row in pts for v in row.values());measured=sum(e['status']=='measured' for e in seg)
 bounds=dict(lower=str(lo),upper=str(hi),width=str(hi-lo))
 return dict(points=pts,segments=seg,coverage=dict(coordinates=str(F(seen,2*len(p))),vertices=str(F(sum(valid),len(p))),segments=str(F(measured,len(seg))),observed_coordinates=seen,declared_coordinates=2*len(p),measured_segments=measured,declared_segments=len(seg)),known_length=bounds,complete_length=bounds if measured==len(seg) else None,closed=c,digits=k,scope='Known valid adjacent segment sum only; never bridges missing vertices; incomplete upper bound is not a full path bound.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input limit');print(json.dumps(audit(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
