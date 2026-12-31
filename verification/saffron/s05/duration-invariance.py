import json,hashlib,sys
from pathlib import Path
from datetime import datetime,timezone,timedelta
from fractions import Fraction as F
from decimal import Decimal
from duration_weighted import coarsen,Refusal
E=datetime(1970,1,1,tzinfo=timezone.utc)
def stamp(t):return (E+timedelta(seconds=t)).isoformat(timespec='seconds').replace('+00:00','Z')
cases=[]
def evaluate(id,triples,semantics,policy,expected):
 args=dict(start=stamp(0),end=stamp(120),target_seconds=120,value_semantics=semantics,coverage_policy=policy,intervals=[dict(start=stamp(a),end=stamp(b),value=Decimal(v)) for a,b,v in triples])
 try:
  r=coarsen(args);s=r['summary'];actual={k:s[k] for k in ('covered_seconds','uncovered_seconds','value_seconds','covered_duration_mean')}
 except Refusal as e:actual={'refused':str(e)}
 cases.append(dict(id=id,args=dict(start=args['start'],end=args['end'],target_seconds=120,value_semantics=semantics,coverage_policy=policy,intervals=[dict(start=stamp(a),end=stamp(b),exact_decimal=v) for a,b,v in triples]),expected=expected,actual=actual,pass_=actual==expected))
base=[(0,1,'100'),(1,100,'0')]
want=dict(covered_seconds=100,uncovered_seconds=20,value_seconds='100',covered_duration_mean='1')
evaluate('concentrated-duration-weight',base,'constant','report',want)
evaluate('constant-split-invariant',[(1,34,'0'),(34,100,'0'),(0,1,'100')],'constant','report',want)
evaluate('uncovered-refusal',base,'constant','reject',{'refused':'uncovered_duration_rejected'})
tiny='0.0000000000000001';large='1000000000000000000000000000000'
x=[(0,1,large),(1,2,'-'+large),(2,60,tiny)]
want2=dict(covered_seconds=60,uncovered_seconds=60,value_seconds=str(F(58,10**16)),covered_duration_mean=str(F(58,60*10**16)))
evaluate('exact-high-dynamic-cancellation',x,'interval_average','report',want2)
evaluate('same-intervals-permuted',[x[2],x[0],x[1]],'interval_average','report',want2)
# Incorrect record-count mean and uncovered-as-zero denominators fail original case,
# split invariance fails record-count mean; distinct from splitting unknown averages.
assert F(100,2)!=1 and F(100,3)!=1 and F(100,120)!=1
print(json.dumps(dict(target_commit='8a8a29011ad8ccf7a2057b56410848f941c550c4',target_sha256=hashlib.sha256(Path('duration_weighted.py').read_bytes()).hexdigest(),python=sys.version,scope='duration-supported exact mean only, no weighted variance/quantile or external observations, no interpolation',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
