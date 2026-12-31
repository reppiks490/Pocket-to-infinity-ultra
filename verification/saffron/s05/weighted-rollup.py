import json,sys,hashlib,copy
from fractions import Fraction as F
from datetime import datetime,timedelta,timezone
from pathlib import Path
from rollup import rollup,Invalid
E=datetime(2026,1,1,tzinfo=timezone.utc)
def stamp(s):return (E+timedelta(seconds=s)).isoformat(timespec='seconds').replace('+00:00','Z')
def fmt(v):return str(v) if v is not None else None
C=('expected','observed','count','null_count','missing_count')
S=('sum','min','max','mean','first','last')
def make(groups):
 bins=[]
 for i,g in enumerate(groups):
  vals=[F(v) for v in g if v is not None];n=len(vals);total=sum(vals,F(0))
  b=dict(start=stamp(i*60),end=stamp((i+1)*60),expected=60,observed=len(g),count=n,null_count=len(g)-n,missing_count=60-len(g))
  b.update(dict(zip(S,map(fmt,[total,min(vals),max(vals),total/n,vals[0],vals[-1]] if n else [None]*6))))
  bins.append(b)
 totals={k:sum(b[k] for b in bins) for k in C}
 total=sum((F(b['sum']) for b in bins if b['sum'] is not None),F(0))
 return dict(bins=bins,source_seconds=1,target_seconds=60,null_policy='skip',missing_policy='count',summary={**totals,'input_sum':fmt(total),'output_sum':fmt(total),'checks':dict.fromkeys(('count_exact','grid_exact','null_exact','observed_exact','observed_partition_exact','sum_exact'),True)})
cases=[]
for label,groups,known in [
 ('concentrated-positive',[[1000],[0]*59],'50/3'),
 ('zero-weight-empty',[[None]*60,[3,3,3]],'3'),
 ('exact-cancellation',[[10**40],[-10**40]+['1/3']*59],'59/183'),
 ('duplicate-ties',[[2]*60,[2]],'2'),
 ('balanced-fraction',[['1/7'],['2/7']*59],'17/60')]:
 r=make(groups);result=rollup({'report':r,'target_seconds':120})['bins'][0]
 expected=known
 # Last case is independently 119/(7*60)=17/60.
 cases.append(dict(id=label,groups=groups,expected=expected,actual=result['mean'],count=result['count'],pass_=result['mean']==expected))
bad=make([[1000],[0]*59]);wrong=(F(bad['bins'][0]['mean'])+F(bad['bins'][1]['mean']))/2
assert wrong!=F(50,3)
bad['bins'][0]['mean']='500'
try:rollup({'report':bad,'target_seconds':120});actual='ACCEPTED'
except Invalid as e:actual=str(e)
cases.append(dict(id='inconsistent-child-mean',expected='bin_statistic_inconsistent',actual=actual,pass_=actual=='bin_statistic_inconsistent'))
print(json.dumps(dict(target_commit='f44ed285a3891901976425f19b467076911320b4',target_sha256=hashlib.sha256(Path('rollup.py').read_bytes()).hexdigest(),scope='count-weighted means only; variance and quantiles not implemented by target',python=sys.version,wrong_unweighted_average=str(wrong),cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
