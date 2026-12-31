import json,hashlib,sys,itertools
from pathlib import Path
from missingness import report
C=['a','b','c'];S=['MISSING','NULL','OBSERVED'];cases=[]
# Four even and four odd binary presence vectors yield identical pairwise margins.
# Repeat with null rather than absent, to distinguish observed field presence from explicit null.
for inactive in ['MISSING','NULL']:
 reports={}
 for parity in [0,1]:
  masks=[m for m in itertools.product([0,1],repeat=3) if sum(m)%2==parity]
  rows=[]
  for mask in masks:
   row={}
   for i,v in enumerate(mask):
    if v:row[C[i]]=[0,False,''][i]
    elif inactive=='NULL':row[C[i]]=None
   rows.append(row)
  result=report(rows,C);reports[parity]=result
  # Known combinatorial oracle: each pair has all four binary states once, each column 2 of each.
  pat=[dict(states=[('OBSERVED' if v else inactive) for v in mask],count=1) for mask in masks]
  pat.sort(key=lambda q:q['states'])
  matrix={x:{y:int(x in (inactive,'OBSERVED') and y in (inactive,'OBSERVED')) for y in S} for x in S}
  expected=dict(patterns=pat,columns=[dict(column=k,denominator=4,absent=2 if inactive=='MISSING' else 0,null=2 if inactive=='NULL' else 0,observed=2,unobserved=2) for k in C],matrices=[matrix]*3,counts=[[4,1,3,2,1]]*3)
  actual=dict(patterns=result['patterns'],columns=result['column_counts'],matrices=[p['states'] for p in result['pairs']],counts=[[p['denominator'],p['joint_missing'],p['either_missing'],p['exactly_one_missing'],p['both_observed']] for p in result['pairs']])
  cases.append(dict(id=f'{inactive}-parity-{parity}',args=dict(rows=rows,columns=C),expected=expected,actual=actual,pass_=expected==actual))
 # Naive inference from pairwise/column margins cannot distinguish the 3-way patterns.
 a,b=reports[0],reports[1];assert a['pairs']==b['pairs'] and a['column_counts']==b['column_counts'] and a['patterns']!=b['patterns']
 allobs=lambda r:sum(p['count'] for p in r['patterns'] if p['states']==['OBSERVED']*3)
 assert (allobs(a),allobs(b))==(0,1)
print(json.dumps(dict(target_commit='4b7bad0a4d706d1b81fca2173cb835a80b92a912',target_sha256=hashlib.sha256(Path('missingness.py').read_bytes()).hexdigest(),python=sys.version,scope='observed count patterns only, no missing-at-random or causal inference, no imputation',negative_control='pairwise and marginal equality does not determine three-way all-observed count: 0 vs 1',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
