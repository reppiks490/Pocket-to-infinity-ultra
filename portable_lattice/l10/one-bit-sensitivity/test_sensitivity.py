import copy,hashlib,itertools,json,subprocess,sys,unittest,random,tempfile,shutil
from collections import Counter
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];CLI=HERE/'sensitivity.py'
B=ROOT/'portable_lattice/l10/joint-feasibility/joint_feasibility.py'
C=ROOT/'portable_lattice/l10/multi-metric-joint/multi_metric.py'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def call(path,q):return subprocess.run([sys.executable,'-I','-B',str(path)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,cwd=ROOT,timeout=120)
def pin(c):
 c=copy.deepcopy(c)
 for m in c['metrics']:
  req=dict(coupled_request=c['coupled_request'],metric=m['metric'],constraints=m['constraints'])
  p=call(B,req);assert p.returncode==0,p.stderr;m['receipt_sha256']=sha(p.stdout)
 p=call(C,c);assert p.returncode==0,p.stderr
 return dict(joint_request=c,joint_stdout_sha256=sha(p.stdout))
def row(i,e='unknown',inv=True,r='none'):return dict(id=i,eligibility=e,invited=inv,response_status=r)
def example(uninvited=False,shared=True):
 rows=[row('private-fixed-a','eligible',True,'complete'),row('private-fixed-b','eligible',True,'none'),row('private-a','unknown',True,'complete'),row('private-b','unknown',not uninvited,'none')]
 return dict(coupled_request=dict(roster_ids=[x['id'] for x in rows],shared_unknown_ids=['private-a','private-b'] if shared else [],waves=[dict(wave_id=w,records=copy.deepcopy(rows)) for w in ('before','after')]),metrics=[dict(metric='invited_eligible_complete',constraints=[dict(target='before_rate',op='==',value='1/2')]),dict(metric='eligible_nonexcluded_recorded_response',constraints=[dict(target='after_rate',op='>=',value='0')])])
LABELS=('pass','fail','undefined')
def lab(b):return 'undefined' if b is None else 'pass' if b else 'fail'
def direction(a,b):
 if a is None:return 'both_undefined' if b is None else 'from_undefined'
 if b is None:return 'to_undefined'
 return 'increase' if b>a else 'decrease' if b<a else 'equal'
def oracle(c):
 spec=c['coupled_request'];rows=[w['records'] for w in spec['waves']]
 shared=set(spec['shared_unknown_ids'])
 unknown=[[r['id'] for r in w if r['eligibility']=='unknown'] for w in rows]
 choices=[list(itertools.chain.from_iterable(itertools.combinations(u,n) for n in range(len(u)+1))) for u in unknown]
 states={}
 for x,y in itertools.product(*choices):
  if any((i in x)!=(i in y) for i in shared):continue
  z=[];g=[];ind=[]
  for m in c['metrics']:
   rates=[]
   for w,chosen in zip(rows,(x,y)):
    eligible=[r for r in w if (r['eligibility']=='eligible' or r['id'] in chosen) and (not m['metric'].startswith('invited_') or r['invited'])]
    accepted=[r for r in eligible if r['invited'] and (r['response_status']=='complete' or ('nonexcluded' in m['metric'] and r['response_status']=='partial'))]
    rates.append(Fraction(len(accepted),len(eligible)) if eligible else None)
   a,b=rates;d=None if a is None or b is None else b-a;z.append([a,b,d])
   if d is None:flags=[None]*len(m['constraints']);g.append(None)
   else:
    vals=dict(before_rate=a,after_rate=b,change=d);flags=[]
    for t in m['constraints']:
     v,k=vals[t['target']],Fraction(t['value']);flags.append({'==':v==k,'<':v<k,'>':v>k,'<=':v<=k,'>=':v>=k}[t['op']])
    g.append(all(flags))
   ind.append(flags)
  states[frozenset((j,i) for j,u in enumerate((x,y)) for i in u)]=(z,g,ind,None if None in g else all(g))
 total=Counter();kinds={'shared':Counter(),'occurrence':Counter()}
 for x,a in states.items():
  for y,b in states.items():
   if not x<y:continue
   diff=y-x
   if len(diff)==1 and next(iter(diff))[1] not in shared:kind='occurrence'
   elif len(diff)==2 and {i for j,i in diff}<=shared and len({i for j,i in diff})==1:kind='shared'
   else:continue
   for dest in (total,kinds[kind]):
    dest['edges']+=1;dest['joint',lab(a[3]),lab(b[3])]+=1
    for j in range(2):
     dest['group',j,lab(a[1][j]),lab(b[1][j])]+=1
     for h,(f1,f2) in enumerate(zip(a[2][j],b[2][j])):dest['individual',j,h,lab(f1),lab(f2)]+=1
     for h,(v1,v2) in enumerate(zip(a[0][j],b[0][j])):dest['rate',j,h,direction(v1,v2)]+=1
 return states,total,kinds
def check_bucket(test,got,want,c):
 test.assertEqual(got['edge_count'],want['edges'])
 matrix=lambda p:{a:{b:want[(*p,a,b)] for b in LABELS} for a in LABELS}
 test.assertEqual(got['joint_transition'],matrix(('joint',)))
 for j,row in enumerate(got['per_metric']):
  test.assertEqual(row['group_transition'],matrix(('group',j)))
  test.assertEqual(row['constraint_transitions'],[matrix(('individual',j,k)) for k in range(len(c['metrics'][j]['constraints']))])
  for k,name in enumerate(('before_rate','after_rate','change')):
   test.assertEqual(row['rate_directions'][name],{v:want['rate',j,k,v] for v in ('increase','decrease','equal','both_undefined','from_undefined','to_undefined')})
class Sensitivity(unittest.TestCase):
 def check(self,c):
  q=pin(c);p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''));r=json.loads(p.stdout)
  states,total,kinds=oracle(c)
  self.assertEqual(r['assignment_count'],len(states));check_bucket(self,r['all_edges'],total,c)
  for kind in kinds:check_bucket(self,r['by_variable_kind'][kind],kinds[kind],c)
  self.assertNotIn(b'private-',p.stdout);return r
 def test_equal_count_different_edges(self):
  a=self.check(example());b=self.check(example(True));self.assertEqual(a['joint_satisfying_assignment_count'],2);self.assertEqual(b['joint_satisfying_assignment_count'],2)
  for r,n in ((a,4),(b,2)):
   m=r['all_edges']['joint_transition'];self.assertEqual(m['pass']['fail']+m['fail']['pass'],n)
 def test_occurrence_and_shared(self):
  self.check(example(shared=False));c=example();c['coupled_request']['shared_unknown_ids']=['private-a'];self.check(c)
 def test_undefined_and_no_variables(self):
  c=example();s=c['coupled_request'];s['roster_ids']=['private-a'];s['shared_unknown_ids']=['private-a']
  for w in s['waves']:w['records']=[row('private-a',r='complete')]
  r=self.check(c);self.assertEqual(r['all_edges']['joint_transition']['undefined']['fail'],1)
  for w in s['waves']:w['records'][0]['eligibility']='eligible'
  s['shared_unknown_ids']=[];self.assertEqual(self.check(c)['all_edges']['edge_count'],0)
 def test_refused_hash_and_wire(self):
  q=pin(example());q['joint_stdout_sha256']='0'*64
  self.assertEqual(call(CLI,q).returncode,2)
  for raw in (b'{"joint_request":{},"joint_request":{}}',b'{"joint_request":1}',b'\xff'):
   p=call(CLI,raw);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b'')
 def test_seeded_adjacency(self):
  rng=random.Random(162)
  for _ in range(12):
   c=example(shared=False);s=c['coupled_request']
   s['shared_unknown_ids']=[i for i in ('private-a','private-b') if rng.randrange(2)]
   for w in s['waves']:
    for r in w['records']:
     if r['eligibility']=='unknown':
      r['invited']=bool(rng.randrange(2));r['response_status']=rng.choice(['complete','partial','none']) if r['invited'] else 'none'
   for m in c['metrics']:
    m['constraints']=[dict(target=rng.choice(['before_rate','after_rate','change']),op=rng.choice(['==','<=','>=','<','>']),value=rng.choice(['0','1/2','1']))]
   self.check(c)
 def test_actual_max_bound(self):
  c=example();s=c['coupled_request'];ids=['synthetic-'+str(i) for i in range(12)]
  s['roster_ids']=['private-fixed-a','private-fixed-b']+ids;s['shared_unknown_ids']=ids
  for w in s['waves']:w['records']=w['records'][:2]+[row(i,r='complete') for i in ids]
  q=pin(c);p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''));r=json.loads(p.stdout)
  self.assertEqual(r['assignment_count'],4096);self.assertEqual(r['all_edges']['edge_count'],24576)
  self.assertEqual(r['all_edges']['joint_transition']['pass']['fail'],12);self.assertEqual(r['all_edges']['joint_transition']['fail']['fail'],24564)
  self.assertEqual(r['by_variable_kind']['occurrence']['edge_count'],0)
  c['coupled_request']['roster_ids'].append('extra');c['coupled_request']['shared_unknown_ids'].append('extra')
  for w in c['coupled_request']['waves']:w['records'].append(row('extra',r='complete'))
  q['joint_request']=c;p=call(CLI,q);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b'')
 def test_wire_cap_and_duplicate_constraints(self):
  q=pin(example());raw=canon(q);n=1048576+1024
  self.assertEqual(call(CLI,raw+b' '*(n-len(raw))).returncode,0)
  self.assertEqual(call(CLI,raw+b' '*(n+1-len(raw))).returncode,2)
  q['joint_request']['metrics'][0]['constraints']*=9
  self.assertEqual(call(CLI,q).returncode,2)
 def test_preactivation_gate(self):
  q=pin(example());deps=['bounds/eligibility_bounds.py','coupled-wave-bounds/coupled_bounds.py','joint-feasibility/joint_feasibility.py','multi-metric-joint/multi_metric.py','survey_flow.py']
  with tempfile.TemporaryDirectory() as td:
   dst=Path(td)/'portable_lattice/l10';dst.mkdir(parents=True);local=dst/'one-bit-sensitivity/sensitivity.py';local.parent.mkdir();shutil.copyfile(CLI,local)
   for dep in deps:
    p=dst/dep;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/'portable_lattice/l10'/dep,p)
   for dep in deps:
    p=dst/dep;orig=p.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';p.write_bytes(marker+b' '*(len(orig)-len(marker)))
    r=call(local,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
    p.unlink();r=call(local,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));p.write_bytes(orig)
if __name__=='__main__':unittest.main(verbosity=2)
