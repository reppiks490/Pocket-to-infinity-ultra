"""Sparse ordinary equality coverage, no inferred coefficients or zeros."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction as F
from linear_system import solve,num,need,unique
PIN='be85cd349a0cadad6368a4c11a7d2692b7efceab3730e63847cd3cdf50ec77a5'
def state(row,key):
 if key not in row:return dict(state='absent')
 v=row[key]
 if v is None:return dict(state='null',raw=v)
 if type(v) is str and not v.strip():return dict(state='blank',raw=v)
 try:q=num(v)
 except ValueError:return dict(state='invalid',raw=v)
 return dict(state='observed',raw=v,exact=str(q))
def audit(d):
 need(hashlib.sha256(Path(__file__).with_name('linear_system.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 need(type(d) is dict and set(d)=={'columns','equations'},'schema');n,e=d['columns'],d['equations'];need(type(n)is int and 1<=n<=12 and type(e)is list and 1<=len(e)<=12,'shape bound')
 rows=[];A=[];b=[];indices=[];keys=[str(i) for i in range(n)]
 for i,r in enumerate(e):
  need(type(r)is dict and set(r)<={'coefficients','rhs'} and type(r.get('coefficients'))is dict and set(r['coefficients'])<=set(keys),'row schema')
  c=[state(r['coefficients'],k) for k in keys];v=state(r,'rhs');complete=all(x['state']=='observed' for x in c+[v]);rows.append(dict(index=i,cells=c,rhs=v,complete=complete))
  if complete:
   indices.append(i);A.append([r['coefficients'][k] for k in keys]);b.append(r['rhs'])
 observed=solve(dict(matrix=A,rhs=b)) if A else None
 if len(indices)==len(e):status=observed['status']
 elif observed and observed['status']=='inconsistent':status='inconsistent_by_observed_subset'
 else:status='unknown_incomplete'
 per=[sum(r['cells'][j]['state']=='observed' for r in rows) for j in range(n)];rhs=sum(r['rhs']['state']=='observed' for r in rows)
 return dict(columns=n,rows=rows,complete_indices=indices,observed=observed,full_status=status,coverage=dict(declared_rows=len(e),complete_rows=len(indices),declared_coefficients=len(e)*n,observed_coefficients=sum(per),observed_per_column=per,observed_rhs=rhs,complete_fraction=str(F(len(indices),len(e)))),scope='Only complete reported equations solved. No inferred zero. Contradictory observed subset proves inconsistency; otherwise incomplete full system remains unknown.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input bound');print(json.dumps(audit(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
