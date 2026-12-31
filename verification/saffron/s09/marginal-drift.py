import json,hashlib,sys
from fractions import Fraction as F
from pathlib import Path
from schema_drift import compare
p=Path('higher-order-result.json').read_bytes();assert hashlib.sha256(p).hexdigest()=='50886b197f7cd65096befb3c75e95591cee6a413bc30084845a3b08857cc17fe'
prior={r['id']:r for r in json.loads(p)['cases']}
cases=[]
def checked(id,b,a,expect,input_desc):
 r=compare(b,a)
 fields=[dict(field=x['field'],presence=x['presence_change'],added=x['types_added'],removed=x['types_removed'],absent=x['absent_rate_change'],null=x['null_rate_change'],before_required=x['before']['required_observed'],after_required=x['after']['required_observed']) for x in r['fields']]
 actual=dict(rows_before=r['rows_before'],rows_after=r['rows_after'],fields=fields)
 cases.append(dict(id=id,input=input_desc,input_sha256=hashlib.sha256(json.dumps(dict(before=b,after=a),sort_keys=True,separators=(',',':')).encode()).hexdigest(),expected=expect,actual=actual,pass_=actual==expect))
for mode in ['MISSING','NULL']:
 ar=prior[mode+'-parity-0'];br=prior[mode+'-parity-1'];b=ar['args']['rows'];a=br['args']['rows']
 assert ar['actual']['patterns']!=br['actual']['patterns']
 # Same marginals do not imply joint distribution nor aligned-row stability.
 want=dict(rows_before=4,rows_after=4,fields=[dict(field=k,presence='observed_on_both_sides',added=[],removed=[],absent='unchanged',null='unchanged',before_required=mode=='NULL',after_required=mode=='NULL') for k in ['a','b','c']])
 checked(mode+'-pairwise-identical-shape-diff',b,a,want,dict(before=b,after=a,prior='S03 PR185; known changed 3-way patterns'))
b=[{}]+[{'x':0}]*998;a=[{}]+[{'x':0}]*999
want=dict(rows_before=999,rows_after=1000,fields=[dict(field='x',presence='observed_on_both_sides',added=[],removed=[],absent='decreased',null='unchanged',before_required=False,after_required=False)])
checked('small-proportion-drift',b,a,want,dict(generator='one absent + 998/999 observed zero rows'))
assert F(1,999)>F(1,1000) and round(float(F(1,999))*100,1)==round(float(F(1,1000))*100,1) # rounded rate comparison misses change
print(json.dumps(dict(target_commit='b5a2ec877391b710e84a3487b6f91e3673b2d107',target_sha256=hashlib.sha256(Path('schema_drift.py').read_bytes()).hexdigest(),python=sys.version,scope='observed marginal schema drift, not cohort/joint pattern or migration safety; prior S03 receipt reused as evidence not new input',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
