"""Declared sparse abstract interpolation nodes; no inferred missing coordinates."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction as F
from poly_interp import interpolate,rational,unique,need
PIN='db94100a897655e112e5c5b96168de777d1b228fa87fdab2ef1e2d964a2e99bf'
def typed(a,k):
 if k not in a:return dict(state='absent')
 v=a[k]
 if v is None:return dict(state='null',raw=v)
 if type(v)is str and not v.strip():return dict(state='blank',raw=v)
 try:f=rational(v)
 except ValueError:return dict(state='invalid',raw=v)
 return dict(state='observed',raw=v,exact=str(f))
def audit(d):
 need(hashlib.sha256(Path(__file__).with_name('poly_interp.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 need(type(d)is dict and set(d)=={'points','queries'},'schema');p,q=d['points'],d['queries'];need(type(p)is list and 2<=len(p)<=12 and type(q)is list and len(q)<=64,'bounds')
 for v in q:rational(v)
 rows=[];good=[];xs=[]
 for i,a in enumerate(p):
  need(type(a)is dict and set(a)<={'x','y'},'point schema');x,y=typed(a,'x'),typed(a,'y');ok=x['state']==y['state']=='observed';rows.append(dict(index=i,x=x,y=y,complete=ok))
  if x['state']=='observed':xs.append(x['exact'])
  if ok:good.append(a)
 n=len(good);coverage=dict(declared=len(p),observed_x=len(xs),observed_y=sum(r['y']['state']=='observed' for r in rows),complete=n,complete_fraction=str(F(n,len(p))))
 known=None
 if len(xs)!=len(set(xs)):status='invalid_duplicate_x'
 elif n<2:status='insufficient_complete_nodes'
 else:
  known=interpolate(dict(points=good,queries=q));status='complete' if n==len(p) else 'unknown_incomplete'
 return dict(rows=rows,coverage=coverage,known=known,full=known if status=='complete' else None,status=status,scope='Known-subset polynomial is a different mathematical construction, not a reconstruction of missing nodes; complete result null unless all declared nodes are valid. No prediction.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(audit(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
