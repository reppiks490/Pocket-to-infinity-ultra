"""Independent exact integer quotient rounding and exhaustive small abstract partitions."""
from itertools import product
from collections import defaultdict
from count_label import bounds
from count_partition import evaluate
from sparse_count import evaluate as sparse
import json
def round_count(k,n,p,m):
 q,r=divmod(k*100*10**p,n)
 return q+int(2*r>n or 2*r==n and (m=='half_up' or q%2==1))
def display(q,p):
 if not p:return str(q)
 a,b=divmod(q,10**p);return f'{a}.{b:0{p}d}'
def label(q,p,m):return dict(display=display(q,p),places=p,mode=m)
def main():
 cases=0;checks=0;partition_cases=0;naive=0;witnesses=0
 for n,p,m in product(range(1,31),range(3),['half_even','half_up']):
  found=defaultdict(list)
  for k in range(n+1):found[round_count(k,n,p,m)].append(k)
  probes=set(found)|{0,100*10**p,50*10**p,33*10**p}
  for q in probes:
   row=bounds(n,label(q,p,m));w=found[q]
   assert row['compatible']==bool(w)
   assert row['minimum']==(min(w) if w else None) and row['maximum']==(max(w) if w else None)
   assert row['possible_count_values']==len(w)
   cases+=1;checks+=4
 for n,m in product(range(1,13),['half_even','half_up']):
  grouped=defaultdict(list)
  for a in range(n+1):
   for b in range(n-a+1):
    v=(a,b,n-a-b);t=tuple(round_count(k,n,0,m) for k in v);grouped[t].append(v);witnesses+=1
  probes=set(grouped)|set(product([0,25,33,50,67,75,100],repeat=3))
  for t in sorted(probes):
   r=evaluate(dict(denominator=n,categories=[dict(id=str(i),label=label(q,0,m)) for i,q in enumerate(t)]))
   vs=grouped[t];assert r['compatible']==bool(vs)
   for i,rr in enumerate(r['categories']):
    assert rr['partition_minimum']==(min(v[i] for v in vs) if vs else None)
    assert rr['partition_maximum']==(max(v[i] for v in vs) if vs else None)
   partition_cases+=1;checks+=7
   if (sum(t)==100)!=bool(vs):naive+=1
 ids=[str(i) for i in range(6)]
 for mask in range(64):
  rs=[dict(id=i,value=label(0,0,'half_even')) for k,i in enumerate(ids) if mask>>k&1]
  r=sparse(dict(denominator=100,declared_ids=ids,records=rs))
  assert r['observed']==len(rs)
  assert r['complete_compatible'] is (False if mask==63 else None)
 # independently reject a tempting incorrect boundary at a half-even tie.
 r=bounds(8,label(12,0,'half_up'));assert not r['compatible'] and round_count(1,8,0,'half_up')==13
 # Large denominator, endpoints of exact intervals without exhaustive enumeration.
 for n in (10**9,10**9-1):
  for p,m,q in product(range(3),['half_even','half_up'],[0,1,50]):
   r=bounds(n,label(q,p,m))
   if r['compatible']:
    lo,hi=r['minimum'],r['maximum']
    assert round_count(lo,n,p,m)==q==round_count(hi,n,p,m)
    if lo:assert round_count(lo-1,n,p,m)!=q
    if hi<n:assert round_count(hi+1,n,p,m)!=q
 print(json.dumps(dict(count_label_cases=cases,partition_cases=partition_cases,enumerated_partition_witnesses=witnesses,exact_checks=checks,naive_sum_disagreements=naive,sparse_masks=64,negative_tie_control=True,mismatches=0,scope='synthetic abstract non-sensitive count compatibility; bounded independent oracle, not installed host'),sort_keys=True))
if __name__=='__main__':main()
