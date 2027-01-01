"""Declared abstract category-count coverage; paired subset not full comparison."""
import json,sys,hashlib
from pathlib import Path
from fractions import Fraction as F
from histogram_compare import categories,count,compare,unique,need
PIN='e817bde2c76c66db2fb5ba19a75e706ddcccbe92f2d0ae731886e3be338a2d02'
def state(a,k):
 if k not in a:return dict(state='absent')
 v=a[k]
 if v is None:return dict(state='null',raw=v)
 if type(v)is str and not v.strip():return dict(state='blank',raw=v)
 try:c=count(v)
 except ValueError:return dict(state='invalid',raw=v)
 return dict(state='observed',raw=v,exact=str(c))
def audit(d):
 need(hashlib.sha256(Path(__file__).with_name('histogram_compare.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 need(type(d)is dict and set(d)=={'categories','left','right'},'schema');k=categories(d['categories']);a,b=d['left'],d['right'];need(type(a)is dict and type(b)is dict and set(a)<=set(k) and set(b)<=set(k),'declared categories only')
 rows=[dict(id=x,left=state(a,x),right=state(b,x))for x in k];paired=[r for r in rows if r['left']['state']==r['right']['state']=='observed'];summary={}
 for side in ('left','right'):
  good=[int(r[side]['exact'])for r in rows if r[side]['state']=='observed']
  summary[side]=dict(declared=len(k),observed=len(good),coverage=str(F(len(good),len(k))),observed_total=str(sum(good)) if good else None,full_total=str(sum(good)) if len(good)==len(k) else None)
 known=None;full=len(paired)==len(k);p=[r['id']for r in paired];l={r['id']:r['left']['exact']for r in paired};q={r['id']:r['right']['exact']for r in paired}
 if p and sum(map(int,l.values()))>0 and sum(map(int,q.values()))>0:known=compare(dict(categories=p,left=l,right=q));status='complete' if full else 'unknown_incomplete'
 else:status='invalid_zero_total' if full else 'insufficient_paired_counts'
 return dict(summary,paired=len(p),paired_fraction=str(F(len(p),len(k))),rows=rows,known=known,full=known if status=='complete' else None,status=status,scope='Paired known-category subset is renormalized separately; not the full count comparison. Missing is not zero; no prediction or classification.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(audit(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
