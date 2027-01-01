"""Sparse abstract coefficients, explicitly unobserved terms stay unknown."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction as F
from sequence_product import product,rational,need,unique
PIN='ade677864a888e4278fc1dfa3580204a352fa977a305b1a6a468924a8eb68a28'
def state(v,i):
 k=str(i)
 if k not in v:return dict(index=i,state='absent')
 raw=v[k]
 if raw is None:return dict(index=i,state='null',raw=raw)
 if type(raw)is str and not raw.strip():return dict(index=i,state='blank',raw=raw)
 try:x=rational(raw)
 except ValueError:return dict(index=i,state='invalid',raw=raw)
 return dict(index=i,state='observed',raw=raw,exact=str(x))
def audit(d):
 need(hashlib.sha256(Path(__file__).with_name('sequence_product.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 need(type(d)is dict and set(d)=={'left_count','right_count','left','right'},'schema')
 def side(k):
  n=d[k+'_count'];v=d[k];need(type(n)is int and 1<=n<=32 and type(v)is dict and set(v)<={str(i)for i in range(n)},'side schema');return [state(v,i)for i in range(n)]
 a,b=side('left'),side('right');rows=[];known_total=0;known_pairs=0
 for k in range(len(a)+len(b)-1):
  indices=range(max(0,k-len(b)+1),min(k+1,len(a)));terms=[F(a[i]['exact'])*F(b[k-i]['exact'])for i in indices if a[i]['state']==b[k-i]['state']=='observed'];n=len(indices);m=len(terms);s=sum(terms,F(0));known_pairs+=m;known_total+=s
  rows.append(dict(index=k,declared_pairs=n,known_pairs=m,coverage=str(F(m,n)),known_sum=str(s)if m else None,full=str(s)if m==n else None,status='complete'if m==n else 'partial'if m else 'unavailable'))
 full=known_pairs==len(a)*len(b)
 if full:
  p=product({'left':[x['exact']for x in a],'right':[x['exact']for x in b]});need([r['full']for r in rows]==[r['exact']for r in p['rows']],'composition mismatch')
 return dict(left=a,right=b,coefficients=rows,declared_pairs=len(a)*len(b),known_pairs=known_pairs,known_sum=str(known_total)if known_pairs else None,full_sum=str(known_total)if full else None,status='complete'if full else 'unknown_incomplete',scope='Abstract product of declared finite sequences. Unobserved pair unknown even with observed zero on opposite side; known subset sums not full coefficients unless every pair observed. No imputation or time/physical interpretation.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(audit(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False))
 except (ValueError,TypeError,RecursionError)as e:print(str(e),file=sys.stderr);raise SystemExit(2)
