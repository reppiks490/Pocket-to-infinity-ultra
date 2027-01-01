import copy,itertools,json,hashlib,random,subprocess,sys,tempfile,unittest
from collections import Counter
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2]
B=P.parent/'joint-feasibility'/'joint_feasibility.py';C=P.parent/'multi-metric-joint'/'multi_metric.py';F=P.parent/'eligibility-count-profile'/'profile.py';G=P.parent/'conditional-rate-support'/'conditional_support.py';H=P/'membership.py'
PINS={
 'portable_lattice/l10/bounds/eligibility_bounds.py':'cb301dbca836d3400b0cd1126a0c5ea8de277a681de68089f2832dd82950e4f8',
 'portable_lattice/l10/conditional-rate-support/conditional_support.py':'cce72e6feb7c4c9ca2db5a466c5ca50d4fbb6c350e2a2c6f73915d0c1844a09f',
 'portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py':'eb9037cbdd40d1346bb7a0df74d79064eeb4a12416a33021b2ccc5f13413667b',
 'portable_lattice/l10/eligibility-count-profile/profile.py':'b5dd6addefe0d419b379c92e7f0bea6ebf10ab367919ad627e1188143f6e0783',
 'portable_lattice/l10/joint-feasibility/joint_feasibility.py':'e3f2376b9b06db85822ae390b4175057bd04f25b3f7bf05b3ee93bdb2a9d9f05',
 'portable_lattice/l10/multi-metric-joint/multi_metric.py':'4ecabdaa7bde3d810e5da1006733dec812662138d49ed447b21742d09fd0c80b',
 'portable_lattice/l10/one-bit-sensitivity/sensitivity.py':'ba3f0ae9f429ec146fac2ba196c8edc0b69f3c1a6dc53782dbff071a59a8056c',
 'portable_lattice/l10/survey_flow.py':'de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d'}
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def cli(path,q=None,raw=None):
 return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q) if raw is None else raw,capture_output=True,timeout=180)
def produce(path,q):
 p=cli(path,q);assert p.returncode==0,p.stderr;return p.stdout
def row(i,e='unknown',inv=True,r='none'):return dict(id=i,eligibility=e,invited=inv,response_status=r)
def fixture():
 rows=[row('synthetic-fixed','eligible',True,'none'),row('synthetic-bit','unknown',True,'none')]
 after=[row('synthetic-fixed','eligible',True,'none'),row('synthetic-bit','unknown',True,'complete')]
 return dict(coupled_request=dict(roster_ids=[r['id'] for r in rows],shared_unknown_ids=['synthetic-bit'],waves=[dict(wave_id='before',records=rows),dict(wave_id='after',records=after)]),metrics=[dict(metric='invited_eligible_complete',constraints=[dict(target='after_rate',op='>=',value='0')]),dict(metric='eligible_nonexcluded_recorded_response',constraints=[dict(target='change',op='>=',value='0')])])
def request(q,limits=((0,12),(0,12),(0,12)),targets=(('0','1/2'),('0','0'),('1/2','1/2'))):
 assert all(sha((ROOT/p).read_bytes())==h for p,h in PINS.items())
 q=copy.deepcopy(q)
 for m in q['metrics']:
  m['receipt_sha256']=sha(produce(B,dict(coupled_request=q['coupled_request'],metric=m['metric'],constraints=m['constraints'])))
 f=dict(joint_request=q,joint_stdout_sha256=sha(produce(C,q)))
 g=dict(profile_request=f,profile_stdout_sha256=sha(produce(F,f)),eligibility_count_intervals=[dict(minimum=a,maximum=b) for a,b in limits])
 return dict(conditional_request=g,conditional_stdout_sha256=sha(produce(G,g)),target_pairs=[list(t) for t in targets])
def run(q):return json.loads(produce(H,q))
def oracle(req):
 g=req['conditional_request'];q=g['profile_request']['joint_request'];s=q['coupled_request'];waves=[w['records'] for w in s['waves']];shared=set(s['shared_unknown_ids']);limits=g['eligibility_count_intervals']
 unknown=[[r['id'] for r in w if r['eligibility']=='unknown'] for w in waves]
 choices=[list(itertools.chain.from_iterable(itertools.combinations(ids,n) for n in range(len(ids)+1))) for ids in unknown]
 out=[]
 for a,b in itertools.product(*choices):
  if any((i in a)!=(i in b) for i in shared):continue
  k=(len(set(a)&shared),len(set(a)-shared),len(set(b)-shared))
  if not all(l['minimum']<=i<=l['maximum'] for i,l in zip(k,limits)):continue
  delta=[]
  for m in q['metrics']:
   rates=[]
   for w,selected in zip(waves,(a,b)):
    eligible=[x for x in w if (x['eligibility']=='eligible' or x['id'] in selected) and (not m['metric'].startswith('invited_') or x['invited'])]
    num=sum(x['invited'] and (x['response_status']=='complete' or ('nonexcluded' in m['metric'] and x['response_status']=='partial')) for x in eligible)
    rates.append(Fraction(num,len(eligible)) if eligible else None)
   delta.append(rates[1]-rates[0] if None not in rates else None)
  out.append(tuple(delta))
 return out
def check(q,r):
 records=oracle(q);joint=[x for x in records if None not in x]
 assert r['conditional_assignment_count']==len(records) and r['joint_defined_assignment_count']==len(joint)
 for pair,z in zip(q['target_pairs'],r['queries']):
  a,b=map(Fraction,pair);c=Counter((x==a,y==b) for x,y in joint)
  assert z['both_match']==c[True,True] and z['first_only']==c[True,False] and z['second_only']==c[False,True] and z['neither']==c[False,False] and z['joint_undefined']==len(records)-len(joint)
class Tests(unittest.TestCase):
 def test_falsifier(self):
  q=request(fixture());r=run(q);check(q,r)
  self.assertEqual(r['queries'][0]['both_match'],0)
  self.assertEqual((r['queries'][0]['first_only'],r['queries'][0]['second_only']),(1,1))
  self.assertEqual(r['queries'][1]['both_match'],1)
 def test_empty_and_undefined(self):
  q=request(fixture(),((2,2),(0,0),(0,0)));r=run(q);check(q,r);self.assertEqual(r['status'],'empty_condition')
  s=fixture();x=s['coupled_request'];x['roster_ids']=['a'];x['shared_unknown_ids']=[]
  for w in x['waves']:w['records']=[row('a','eligible',False,'none')]
  q=request(s);r=run(q);check(q,r);self.assertEqual(r['status'],'joint_undefined_only');self.assertEqual(r['queries'][0]['joint_undefined'],1)
 def test_seeded(self):
  rng=random.Random(10417)
  for _ in range(6):
   q=fixture();s=q['coupled_request'];s['shared_unknown_ids']=[] if rng.randrange(2) else ['synthetic-bit']
   for w in s['waves']:
    r=w['records'][1];r['invited']=bool(rng.randrange(2));r['response_status']=rng.choice(['none','partial','complete']) if r['invited'] else 'none'
   q=request(q,tuple((rng.randrange(2),1) for _ in range(3)),(('0','0'),('1/2','0'),('-1/2','0')))
   check(q,run(q))
 def test_refusal(self):
  q=request(fixture())
  for targets in [[],[['0','0']]*2,[['2','0']],[['2/4','0']],[['-0','0']],[['0',1]],[['1/0','0']],[['0','0','0']]]:
   p=cli(H,dict(q,target_pairs=targets));self.assertEqual((p.returncode,p.stdout),(2,b''))
  for bad in [dict(q,conditional_stdout_sha256='0'*64),dict(q,extra=0)]:
   p=cli(H,bad);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for raw in [b'{"a":1,"a":2}',b'{"a":NaN}',b'\xff']:
   p=cli(H,raw=raw);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_partial_and_query_cap(self):
  q=fixture()
  for w in q['coupled_request']['waves']:w['records'][0]['invited']=False
  targets=(('1','1/2'),('0','0'),('0','1'),('1','0'),('-1','0'),('0','-1'),('1/2','-1/2'),('-1/2','1/2'))
  q=request(q,targets=targets);r=run(q);check(q,r)
  self.assertEqual(r['status'],'partial_joint_defined');self.assertEqual(r['queries'][0]['both_match'],1);self.assertEqual(r['queries'][0]['joint_undefined'],1)
  p=cli(H,dict(q,target_pairs=q['target_pairs']+[['1','1']]))
  self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_capacity(self):
  q=fixture();s=q['coupled_request'];rows=[row(f'x{i}',r='complete' if i%2 else 'none') for i in range(8)]
  s['roster_ids']=[r['id'] for r in rows];s['shared_unknown_ids']=s['roster_ids'][:4]
  for w in s['waves']:w['records']=copy.deepcopy(rows)
  z=request(q,((2,2),(2,2),(2,2)),(('0','0'),))
  r=run(z);self.assertEqual(r['conditional_assignment_count'],216);self.assertEqual(r['full_assignment_count'],4096)
 def test_no_echo(self):
  q=request(fixture());p=produce(H,q)
  self.assertNotIn(b'synthetic-bit',p);self.assertNotIn(b'synthetic-fixed',p);self.assertNotIn(b'1/2',p)
 def test_pin_refusal(self):
  q=request(fixture())
  for path in PINS:
   with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);marker=d/'marker'
    for rel in [*PINS,str(H.relative_to(ROOT))]:
     x=d/rel;x.parent.mkdir(parents=True,exist_ok=True);x.write_bytes((ROOT/rel).read_bytes())
    (d/path).write_text(f'from pathlib import Path\nPath({str(marker)!r}).write_text("activated")\n')
    p=cli(d/H.relative_to(ROOT),q);self.assertEqual((p.returncode,p.stdout),(2,b''));self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
