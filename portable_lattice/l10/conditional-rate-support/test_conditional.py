import copy,itertools,json,hashlib,random,subprocess,sys,tempfile,shutil,unittest
from collections import Counter
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent;B=P.parent/'joint-feasibility'/'joint_feasibility.py';C=P.parent/'multi-metric-joint'/'multi_metric.py';F=P.parent/'eligibility-count-profile'/'profile.py';G=P/'conditional_support.py'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(v):return hashlib.sha256(v).hexdigest()
def run(p,q,ok=True):
 r=subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=120)
 if ok:assert r.returncode==0,r.stderr;return json.loads(r.stdout),r.stdout
 assert r.returncode==2 and not r.stdout,(r.returncode,r.stderr)
def row(i,e='unknown',inv=True,r='none'):return dict(id=i,eligibility=e,invited=inv,response_status=r)
def fixture():
 rows=[row('synthetic-fixed','eligible',True,'none'),row('synthetic-bit','unknown',True,'none')]
 after=[row('synthetic-fixed','eligible',True,'none'),row('synthetic-bit','unknown',True,'complete')]
 return dict(coupled_request=dict(roster_ids=[r['id'] for r in rows],shared_unknown_ids=['synthetic-bit'],waves=[dict(wave_id='before',records=rows),dict(wave_id='after',records=after)]),metrics=[dict(metric='invited_eligible_complete',constraints=[dict(target='after_rate',op='>=',value='0')]),dict(metric='eligible_nonexcluded_recorded_response',constraints=[dict(target='change',op='>=',value='0')])])
def request(q,limits=((0,12),(0,12),(0,12))):
 q=copy.deepcopy(q)
 for m in q['metrics']:
  _,o=run(B,dict(coupled_request=q['coupled_request'],metric=m['metric'],constraints=m['constraints']));m['receipt_sha256']=sha(o)
 _,o=run(C,q);f=dict(joint_request=q,joint_stdout_sha256=sha(o));_,o=run(F,f)
 return dict(profile_request=f,profile_stdout_sha256=sha(o),eligibility_count_intervals=[dict(minimum=a,maximum=b) for a,b in limits])
def oracle(req,y):
 q=req['profile_request']['joint_request'];spec=q['coupled_request'];waves=[w['records'] for w in spec['waves']];shared=set(spec['shared_unknown_ids']);limits=req['eligibility_count_intervals']
 unknown=[[r['id'] for r in w if r['eligibility']=='unknown'] for w in waves];choices=[list(itertools.chain.from_iterable(itertools.combinations(ids,n) for n in range(len(ids)+1))) for ids in unknown]
 pairs=[];all_rate=[[],[]];n=0
 for a,b in itertools.product(*choices):
  if any((i in a)!=(i in b) for i in shared):continue
  k=(len(set(a)&shared),len(set(a)-shared),len(set(b)-shared))
  if not all(l['minimum']<=i<=l['maximum'] for i,l in zip(k,limits)):continue
  n+=1;changes=[]
  for j,m in enumerate(q['metrics']):
   rates=[]
   for w,selected in zip(waves,(a,b)):
    eligible=[x for x in w if (x['eligibility']=='eligible' or x['id'] in selected) and (not m['metric'].startswith('invited_') or x['invited'])]
    num=sum(x['invited'] and (x['response_status']=='complete' or ('nonexcluded' in m['metric'] and x['response_status']=='partial')) for x in eligible)
    rates.append(Fraction(num,len(eligible)) if eligible else None)
   delta=rates[1]-rates[0] if None not in rates else None;rates.append(delta);all_rate[j].append(rates);changes.append(delta)
  if None not in changes:pairs.append(tuple(changes))
 assert y['conditional_assignment_count']==n
 assert y['joint_defined_assignment_count']==len(pairs)
 assert y['joint_undefined_assignment_count']==n-len(pairs)
 tup=set(pairs);left={t[0] for t in tup};right={t[1] for t in tup}
 assert y['joint_change_support']==dict(distinct_joint_tuples=len(tup),joint_defined_marginal_support_counts=[len(left),len(right)],marginal_cartesian_tuple_count=len(left)*len(right),unattainable_cartesian_tuple_count=len(left)*len(right)-len(tup))
 for j,m in enumerate(y['metric_support']):
  for i,k in enumerate(('before_rate','after_rate','change')):
   v=[x[i] for x in all_rate[j] if x[i] is not None]
   assert m['coordinates'][k]==dict(defined_assignment_count=len(v),undefined_assignment_count=n-len(v),distinct_defined_values=len(set(v)),minimum=str(min(v)) if v else None,maximum=str(max(v)) if v else None)
class Tests(unittest.TestCase):
 def test_cartesian_holes(self):
  q=request(fixture());y,_=run(G,q);oracle(q,y);self.assertEqual(y['joint_change_support']['joint_defined_marginal_support_counts'],[2,2]);self.assertEqual(y['joint_change_support']['distinct_joint_tuples'],2);self.assertEqual(y['joint_change_support']['unattainable_cartesian_tuple_count'],2)
 def test_conditioned_and_empty(self):
  for limits in [((1,1),(0,0),(0,0)),((2,2),(0,0),(0,0))]:
   q=request(fixture(),limits);y,_=run(G,q);oracle(q,y)
  self.assertEqual(y['conditional_assignment_count'],0);self.assertEqual(y['status'],'empty_condition')
 def test_undefined(self):
  q=fixture();s=q['coupled_request'];s['roster_ids']=['a'];s['shared_unknown_ids']=[]
  for w in s['waves']:w['records']=[row('a','eligible',False,'none')]
  z=request(q);y,_=run(G,z);oracle(z,y);self.assertEqual(y['joint_undefined_assignment_count'],1);self.assertEqual(y['status'],'joint_undefined_only')
 def test_seeded(self):
  rng=random.Random(10107)
  for _ in range(12):
   q=fixture();s=q['coupled_request'];s['shared_unknown_ids']=[] if rng.randrange(2) else ['synthetic-bit']
   for w in s['waves']:
    r=w['records'][1];r['invited']=bool(rng.randrange(2));r['response_status']=rng.choice(['none','partial','complete']) if r['invited'] else 'none'
   bounds=tuple((rng.randrange(2),1) for _ in range(3));z=request(q,bounds);y,_=run(G,z);oracle(z,y)
 def test_cap(self):
  q=fixture();s=q['coupled_request'];rows=[row(f'x{i}',r='complete' if i%2 else 'none') for i in range(8)]
  s['roster_ids']=[r['id'] for r in rows];s['shared_unknown_ids']=s['roster_ids'][:4]
  for w in s['waves']:w['records']=copy.deepcopy(rows)
  z=request(q,((2,2),(2,2),(2,2)));y,_=run(G,z);self.assertEqual(y['conditional_assignment_count'],216);self.assertEqual(y['full_assignment_count'],4096)
 def test_refusals(self):
  q=request(fixture())
  for f in [lambda x:x.update(profile_stdout_sha256='0'*64),lambda x:x['eligibility_count_intervals'][0].update(minimum=3,maximum=2),lambda x:x['eligibility_count_intervals'][1].update(maximum=True),lambda x:x['eligibility_count_intervals'].pop(),lambda x:x.update(extra=True)]:
   z=copy.deepcopy(q);f(z);run(G,z,False)
  raw=canon(q);n=1048576+2048
  self.assertEqual(run(G,raw+b' '*(n-len(raw)))[0],run(G,q)[0])
  for bad in [raw.replace(b'"minimum":0',b'"minimum":-0',1),raw.replace(b'"maximum":12',b'"maximum":13',1),raw.replace(b'"minimum":0',b'"minimum":0.0',1),b'{"x":1,"x":2}',b'\xff',b' '*(n+1)]:run(G,bad,False)
 def test_dependency(self):
  with tempfile.TemporaryDirectory() as td:
   d=Path(td)/'portable_lattice'/'l10';shutil.copytree(P.parent,d);marker=Path(td)/'marker';p=d/'eligibility-count-profile'/'profile.py';p.write_bytes(p.read_bytes()+("\nopen("+repr(str(marker))+").close()\n").encode())
   run(d/P.name/G.name,{},False);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
