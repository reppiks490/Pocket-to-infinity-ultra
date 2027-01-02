"""Fixed offline evidence replay, no product interface."""
import hashlib,json,subprocess,sys
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PINS=json.loads((ROOT/'SOURCE_PINS.json').read_text())
paths={
 'B':'portable_lattice/l10/joint-feasibility/joint_feasibility.py',
 'C':'portable_lattice/l10/multi-metric-joint/multi_metric.py',
 'F':'portable_lattice/l10/eligibility-count-profile/profile.py',
 'G':'portable_lattice/l10/conditional-rate-support/conditional_support.py',
 'H':'portable_lattice/l10/conditional-pair-membership/membership.py',
}
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(obj):return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def preflight():
 for pin in PINS:
  p=ROOT/pin['path'];assert p.is_file() and not p.is_symlink()
  b=p.read_bytes();assert len(b)==pin['size'] and sha(b)==pin['sha256']
preflight()
calls=[]
def invoke(stage,q,code=0):
 if stage=='L18':
  args=[sys.executable,'-B','-s','-m','portable_lattice.l18.intervals.bounds_audit']
 else:args=[sys.executable,'-I','-B',str(ROOT/paths[stage])]
 wire=canon(q)
 p=subprocess.run(args,input=wire,cwd=ROOT,env={'PATH':'/usr/bin:/bin','PYTHONHASHSEED':'0','LC_ALL':'C.UTF-8','TZ':'UTC'},capture_output=True,timeout=90)
 assert p.returncode==code,(stage,p.returncode,p.stderr.decode())
 assert (bool(p.stdout),bool(p.stderr))==((True,False) if code==0 else (False,True))
 calls.append(dict(stage=stage,request_sha256=sha(wire),stdout_sha256=sha(p.stdout),stderr_sha256=sha(p.stderr),exit=code))
 return p.stdout
def row(id_,eligibility,response_status):
 return dict(id=id_,eligibility=eligibility,invited=True,response_status=response_status)
def model(n):
 fixed=[row('synthetic-fixed-'+str(i),'eligible','none') for i in range(n)]
 values=['0',str(Fraction(1,n+1))]
 target=[['0','0'],[values[1],values[1]],['0',values[1]]]
 if n==2:target.extend([[x,x] for x in ('33333333/100000000','16666667/50000000')])
 waves=[dict(wave_id=w,records=fixed+[row('synthetic-bit','unknown',r)]) for w,r in [('before','none'),('after','complete')]]
 coupled=dict(roster_ids=[x['id'] for x in waves[0]['records']],shared_unknown_ids=['synthetic-bit'],waves=waves)
 metrics=[dict(metric='invited_eligible_complete',constraints=[dict(target='after_rate',op='>=',value='0')]),dict(metric='eligible_nonexcluded_recorded_response',constraints=[dict(target='change',op='>=',value='0')])]
 for m in metrics:
  m['receipt_sha256']=sha(invoke('B',dict(coupled_request=coupled,metric=m['metric'],constraints=m['constraints'])))
 c=dict(coupled_request=coupled,metrics=metrics)
 f=dict(joint_request=c,joint_stdout_sha256=sha(invoke('C',c)))
 g=dict(profile_request=f,profile_stdout_sha256=sha(invoke('F',f)),eligibility_count_intervals=[dict(minimum=0,maximum=12)]*3)
 gb=invoke('G',g);gr=json.loads(gb)
 h=dict(conditional_request=g,conditional_stdout_sha256=sha(gb),target_pairs=target)
 result=json.loads(invoke('H',h))
 expected=[(Fraction(bit,n+bit),)*2 for bit in (0,1)]
 assert gr['joint_change_support']['distinct_joint_tuples']==2
 assert [s['coordinates']['change']['maximum'] for s in gr['metric_support']]==[values[1]]*2
 for targetpair,query in zip(target,result['queries']):
  a,b=map(Fraction,targetpair)
  counts=[sum((x==a and y==b) for x,y in expected),sum((x==a and y!=b) for x,y in expected),sum((x!=a and y==b) for x,y in expected),sum((x!=a and y!=b) for x,y in expected)]
  assert counts==[query[k] for k in ('both_match','first_only','second_only','neither')]
 assert result['queries'][1]['membership_status']=='joint_member'
 assert result['queries'][2]['membership_status']=='marginally_supported_joint_absent'
 invoke('H',dict(h,conditional_stdout_sha256='0'*64),2)
 return dict(fixed_count=n,exact_max=values[1],target_pairs=target,membership=[q['membership_status'] for q in result['queries']],counts=[q['both_match'] for q in result['queries']],producer_stdout_sha256=sha(gb))
def geometry(lo,hi,target,code=0):
 common=dict(measurement_id='synthetic-coordinate',window_start='2026-01-01T00:00:00Z',window_end='2026-01-01T00:00:01Z',unit='fraction')
 claims=[dict(common,source_id='synthetic-envelope',revision_id='r1',lower=lo,upper=hi),dict(common,source_id='synthetic-nomination',revision_id='r1',lower=target,upper=target)]
 raw=invoke('L18',dict(claims=claims),code)
 if code:return dict(refused=True)
 report=json.loads(raw);group=report['groups'][0]
 assert group['qualified'] and group['intersection']==dict(lower=target,upper=target)
 return dict(qualified=group['qualified'],intersection=group['intersection'],receipt_sha256=sha(raw))
finite=model(1);nonfinite=model(2)
half=geometry('0','0.5','0.5')
rational=geometry('0','1/3','1/3',2)
left,right='0.33333333','0.33333334'
assert Fraction(left)<Fraction(1,3)<Fraction(right)
assert nonfinite['counts'][-2:]==[0,0]
aprox=[geometry(left,right,x) for x in (left,right)]
print(canon(dict(schema='lattice.evidence.rational_decimal_boundary.v1',finite=finite,nonterminating=nonfinite,finite_decimal_geometry=half,literal_rational_geometry=rational,rounded_decimal_geometry=aprox,oracle='direct two shared-bit cases, exact Fraction; strict enclosure is not membership',calls=calls,product_credit=0,host_or_deployment_verified=False)).decode())
