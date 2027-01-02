import hashlib,json,sys,subprocess,unittest,copy,itertools,random,collections,tempfile,shutil
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];L=ROOT/'portable_lattice/l10'
CLI=Path(__file__).with_name('window_turnover.py')
G=L/'conditional-rate-support/conditional_support.py';F=L/'eligibility-count-profile/profile.py';C=L/'multi-metric-joint/multi_metric.py';B=L/'joint-feasibility/joint_feasibility.py'
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def run(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=120)
def get(p,q):
 x=run(p,q);assert x.returncode==0 and not x.stderr,(x.returncode,x.stderr);return x.stdout
def row(i,e='unknown',inv=True,r='none'):return dict(id=i,eligibility=e,invited=inv,response_status=r)
def fixture(change=True):
 rows=[row('fixed','eligible'),row('bit')]
 after=copy.deepcopy(rows);after[1]['response_status']='complete' if change else 'none'
 return dict(coupled_request=dict(roster_ids=['fixed','bit'],shared_unknown_ids=['bit'],waves=[dict(wave_id='before',records=rows),dict(wave_id='after',records=after)]),metrics=[dict(metric='invited_eligible_complete',constraints=[dict(target='after_rate',op='>=',value='0')]),dict(metric='eligible_nonexcluded_recorded_response',constraints=[dict(target='change',op='>=',value='0')])])
def bind(spec,old,new):
 q=copy.deepcopy(spec)
 for m in q['metrics']:
  m['receipt_sha256']=sha(get(B,dict(coupled_request=q['coupled_request'],metric=m['metric'],constraints=m['constraints'])))
 p=dict(joint_request=q,joint_stdout_sha256=sha(get(C,q)));fpin=sha(get(F,p))
 def cond(l):return dict(profile_request=p,profile_stdout_sha256=fpin,eligibility_count_intervals=[dict(minimum=a,maximum=b) for a,b in l])
 a,b=cond(old),cond(new)
 return dict(old_request=a,new_request=b,old_stdout_sha256=sha(get(G,a)),new_stdout_sha256=sha(get(G,b)))
ZERO=((0,0),(0,0),(0,0));ONE=((1,1),(0,0),(0,0));ALL=((0,12),(0,12),(0,12))
def oracle(req):
 q=req['old_request']['profile_request']['joint_request'];s=q['coupled_request'];shared=set(s['shared_unknown_ids']);waves=[w['records'] for w in s['waves']]
 unknown=[[x['id'] for x in w if x['eligibility']=='unknown'] for w in waves]
 choices=[list(itertools.chain.from_iterable(itertools.combinations(ids,n) for n in range(len(ids)+1))) for ids in unknown]
 support=[collections.Counter(),collections.Counter()];assign=[set(),set()];defined=[set(),set()];lookup={}
 for a,b in itertools.product(*choices):
  if any((i in a)!=(i in b) for i in shared):continue
  k=(len(set(a)&shared),len(set(a)-shared),len(set(b)-shared));changes=[]
  for m in q['metrics']:
   rate=[]
   for w,chosen in zip(waves,(a,b)):
    pool=[r for r in w if (r['eligibility']=='eligible' or r['id'] in chosen) and (not m['metric'].startswith('invited_') or r['invited'])]
    n=sum(r['invited'] and (r['response_status']=='complete' or ('nonexcluded' in m['metric'] and r['response_status']=='partial')) for r in pool)
    rate.append(Fraction(n,len(pool)) if pool else None)
   changes.append(rate[1]-rate[0] if None not in rate else None)
  key=(a,b);pair=tuple(changes) if None not in changes else None;lookup[key]=pair
  for i,v in enumerate(('old_request','new_request')):
   l=req[v]['eligibility_count_intervals']
   if all(x['minimum']<=n<=x['maximum'] for x,n in zip(l,k)):
    assign[i].add(key)
    if pair is not None:defined[i].add(key);support[i][pair]+=1
 def counts(a,b):return dict(common=len(a&b),old_only=len(a-b),new_only=len(b-a))
 common=set(support[0])&set(support[1])
 return counts(*assign),counts(*defined),counts(set(support[0]),set(support[1])),dict(old=sum(support[0][k] for k in common),new=sum(support[1][k] for k in common))
class Test(unittest.TestCase):
 def verify(self,q):
  r=json.loads(get(CLI,q));a,b,c,d=oracle(q)
  self.assertEqual(r['assignment_overlap'],a);self.assertEqual(r['joint_defined_assignment_overlap'],b);self.assertEqual(r['distinct_joint_change_pair_overlap'],c);self.assertEqual(r['assignment_mass_on_common_pairs'],d)
  self.assertEqual(r['old_stdout_sha256'],q['old_stdout_sha256']);self.assertEqual(r['new_stdout_sha256'],q['new_stdout_sha256'])
  self.assertFalse(r['actual_eligibility_inferred']);self.assertFalse(r['rate_values_disclosed']);return r
 def test_equal_pair_support_disjoint_assignment(self):
  r=self.verify(bind(fixture(False),ZERO,ONE))
  self.assertEqual(r['assignment_overlap'],dict(common=0,old_only=1,new_only=1));self.assertEqual(r['distinct_joint_change_pair_overlap'],dict(common=1,old_only=0,new_only=0))
 def test_disjoint_pair_support(self):
  r=self.verify(bind(fixture(True),ZERO,ONE));self.assertEqual(r['distinct_joint_change_pair_overlap'],dict(common=0,old_only=1,new_only=1))
 def test_overlap_and_reversal(self):
  q=bind(fixture(True),ALL,ONE);a=self.verify(q)
  z=dict(old_request=q['new_request'],new_request=q['old_request'],old_stdout_sha256=q['new_stdout_sha256'],new_stdout_sha256=q['old_stdout_sha256']);b=self.verify(z)
  self.assertEqual(a['assignment_overlap']['old_only'],b['assignment_overlap']['new_only'])
 def test_empty_undefined_distinct(self):
  q=fixture();s=q['coupled_request'];s['roster_ids']=['fixed'];s['shared_unknown_ids']=[]
  for w in s['waves']:w['records']=[row('fixed','eligible',False,'none')]
  r=self.verify(bind(q,ZERO,ONE));self.assertEqual((r['old_status'],r['new_status']),('joint_undefined_only','empty_condition'))
 def test_same_condition(self):
  r=self.verify(bind(fixture(True),ALL,ALL));self.assertTrue(r['same_assignment_support']);self.assertTrue(r['same_joint_pair_support'])
 def test_seeded(self):
  rng=random.Random(19)
  for _ in range(4):
   q=fixture();s=q['coupled_request'];s['shared_unknown_ids']=[] if rng.randrange(2) else ['bit']
   for w in s['waves']:
    r=w['records'][1];r['invited']=bool(rng.randrange(2));r['response_status']=rng.choice(['none','partial','complete']) if r['invited'] else 'none'
   old=tuple((rng.randrange(2),1) for x in range(3));new=tuple((rng.randrange(2),1) for x in range(3));self.verify(bind(q,old,new))
 def test_partial_joint_undefined(self):
  q=fixture();s=q['coupled_request'];s['roster_ids']=['bit'];s['shared_unknown_ids']=['bit']
  for w in s['waves']:w['records']=[row('bit')]
  r=self.verify(bind(q,ALL,ONE));self.assertEqual(r['old_status'],'partial_joint_defined');self.assertEqual(r['new_status'],'joint_defined')
  self.assertEqual(r['joint_undefined_assignment_overlap'],dict(common=0,old_only=1,new_only=0))
 def test_full_4096_boundary(self):
  q=fixture();s=q['coupled_request'];rows=[row(f'x{i}',r='complete' if i%2 else 'none') for i in range(8)]
  s['roster_ids']=[r['id'] for r in rows];s['shared_unknown_ids']=s['roster_ids'][:4]
  for w in s['waves']:w['records']=copy.deepcopy(rows)
  a=bind(q,((2,2),(2,2),(2,2)),ALL);r=json.loads(get(CLI,a))
  self.assertEqual(r['full_assignment_count'],4096);self.assertEqual(r['assignment_overlap'],dict(common=216,old_only=0,new_only=3880))
 def test_source_marker(self):
  q=bind(fixture(),ZERO,ONE)
  with tempfile.TemporaryDirectory() as td:
   d=Path(td)
   for src in (CLI,G,F,C,B,L/'one-bit-sensitivity/sensitivity.py',L/'bounds/eligibility_bounds.py',L/'coupled-wave-bounds/coupled_bounds.py',L/'survey_flow.py'):
    p=d/src.relative_to(ROOT);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,p)
   p=d/G.relative_to(ROOT);p.write_bytes(p.read_bytes()+b'\n# benign marker\n')
   x=run(d/CLI.relative_to(ROOT),q);self.assertEqual(x.returncode,2);self.assertFalse(x.stdout)
 def test_refusal(self):
  q=bind(fixture(),ZERO,ONE);a=copy.deepcopy(q);a['new_stdout_sha256']='0'*64
  b=copy.deepcopy(q);b['new_request']['profile_request']['joint_request']['metrics'][0]['constraints'][0]['value']='1'
  c=copy.deepcopy(q);c['new_request']['eligibility_count_intervals'][0]['minimum']=True
  for z in (a,b,c,b'{"x":1,"x":2}',b'{"x":1.0}',b' '*2102273):
   x=run(CLI,z);self.assertEqual(x.returncode,2);self.assertFalse(x.stdout)
if __name__=='__main__':unittest.main()
