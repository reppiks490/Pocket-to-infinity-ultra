"""Sparse matched abstract items; distinguish pair-known comparison from full."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction as F
from rank_compare import compare,rational,ident,unique,need
PIN='f495363473b360717db55c954272e1283f92715b3eb97d62cf8406f14f081c62'
def state(r,k):
 if k not in r:return dict(state='absent')
 v=r[k]
 if v is None:return dict(state='null',raw=v)
 if type(v)is str and not v.strip():return dict(state='blank',raw=v)
 try:x=rational(v)
 except ValueError:return dict(state='invalid',raw=v)
 return dict(state='observed',raw=v,exact=str(x))
def audit(d):
 need(hashlib.sha256(Path(__file__).with_name('rank_compare.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 need(type(d)is dict and set(d)=={'items'},'schema');v=d['items'];need(type(v)is list and 2<=len(v)<=64,'bounds');rows=[];valid=[];ids=set();lc=rc=0
 for r in v:
  need(type(r)is dict and 'id'in r and set(r)<={'id','left','right'},'row schema');i=ident(r['id']);need(i not in ids,'duplicate id');ids.add(i);a,b=(state(r,k)for k in ('left','right'));l=a['state']=='observed';q=b['state']=='observed';lc+=l;rc+=q
  rows.append(dict(id=i,left=a,right=b,status='paired'if l and q else 'incomplete'))
  if l and q:valid.append(r)
 n=len(v)*(len(v)-1)//2;p=len(valid)*(len(valid)-1)//2;known=compare({'items':valid})if p else None;full=len(valid)==len(v)
 return dict(items=rows,declared_items=len(v),left_observed=lc,right_observed=rc,paired_items=len(valid),declared_pairs=n,known_pairs=p,pair_coverage=str(F(p,n)),known=known,full=known if full else None,status='complete'if full else 'unknown_incomplete',scope='Known comparison only over fully observed matched abstract items. Unpaired items excluded, no imputation, known subset denominator differs from full declared pairs; no human ranking or inference.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(audit(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False))
 except (ValueError,TypeError,RecursionError)as e:print(str(e),file=sys.stderr);raise SystemExit(2)
