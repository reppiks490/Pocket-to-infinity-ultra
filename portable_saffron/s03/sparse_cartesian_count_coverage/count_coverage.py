"""Sparse finite count table coverage, no inferred zeros or distributions."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction as F
from count_composition import compose,integer,count,need,unique
PIN='2485b57f3c0eab788b5468e69a9295007917880ba7b35137ed15874d7ae0c32c'
def state(row,key,parse):
 if key not in row:return dict(state='absent')
 v=row[key]
 if v is None:return dict(state='null',raw=v)
 if type(v)is str and not v.strip():return dict(state='blank',raw=v)
 try:n=parse(v)
 except ValueError:return dict(state='invalid',raw=v)
 return dict(state='observed',raw=v,exact=str(n))
def audit(d):
 need(hashlib.sha256(Path(__file__).with_name('count_composition.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 need(type(d)is dict and set(d)=={'left','right'},'schema')
 rows={};coverage={};complete={};duplicates=False
 for side in ('left','right'):
  a=d[side];need(type(a)is list and 1<=len(a)<=32,'side bound');r=[];good=[];labels=[]
  for i,x in enumerate(a):
   need(type(x)is dict and set(x)<={'value','count'},'bin schema');v=state(x,'value',integer);c=state(x,'count',count);ok=v['state']==c['state']=='observed'
   r.append(dict(index=i,value=v,count=c,complete=ok))
   if v['state']=='observed':labels.append(v['exact'])
   if ok:good.append(x)
  duplicates|=len(labels)!=len(set(labels));rows[side]=r;complete[side]=good;coverage[side]=dict(declared=len(a),observed_values=len(labels),observed_counts=sum(x['count']['state']=='observed' for x in r),complete=len(good),complete_fraction=str(F(len(good),len(a))),mapped_count_total=str(sum(int(x['count']) for x in good)))
 full_complete=all(coverage[s]['complete']==coverage[s]['declared'] for s in ('left','right'));known=None
 if duplicates:status='invalid_duplicate_value'
 elif not all(complete[s] and sum(int(v['count']) for v in complete[s])>0 for s in ('left','right')):status='invalid_zero_total' if full_complete else 'unknown_incomplete'
 else:
  known=compose(complete);status='complete' if full_complete else 'unknown_incomplete'
 return dict(rows=rows,coverage=coverage,known=known,full=known if status=='complete' else None,full_status=status,scope='Only complete reported bins may compose known subset. Missing counts are not zeros; subset fractions are not full-table fractions. No prediction or gaming claim.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input bound');print(json.dumps(audit(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
