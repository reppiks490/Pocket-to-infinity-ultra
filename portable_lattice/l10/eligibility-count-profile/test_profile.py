import copy,itertools,json,pathlib,random,subprocess,sys,tempfile,shutil,unittest,importlib.util
from collections import Counter,defaultdict
from fractions import Fraction
P=pathlib.Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('profile',P/'profile.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
B=M.ROOT/'portable_lattice/l10/joint-feasibility/joint_feasibility.py';C=M.ROOT/'portable_lattice/l10/multi-metric-joint/multi_metric.py'
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if type(q) is bytes else M.E.canon(q),capture_output=True,timeout=120)
def pin(q):
 q=copy.deepcopy(q)
 for m in q['metrics']:
  p=call(B,dict(coupled_request=q['coupled_request'],metric=m['metric'],constraints=m['constraints']));assert p.returncode==0,p.stderr;m['receipt_sha256']=M.E.sha(p.stdout)
 p=call(C,q);assert p.returncode==0,p.stderr
 return dict(joint_request=q,joint_stdout_sha256=M.E.sha(p.stdout))
def row(i,e='unknown',inv=True,r='none'):return dict(id=i,eligibility=e,invited=inv,response_status=r)
def fixture(uninvited=False):
 rows=[row('synthetic-fixed-a','eligible',True,'complete'),row('synthetic-fixed-b','eligible',True,'none'),row('synthetic-a','unknown',True,'complete'),row('synthetic-b','unknown',not uninvited,'none')]
 return dict(coupled_request=dict(roster_ids=[x['id'] for x in rows],shared_unknown_ids=['synthetic-a','synthetic-b'],waves=[dict(wave_id=w,records=copy.deepcopy(rows)) for w in ('before','after')]),metrics=[dict(metric='invited_eligible_complete',constraints=[dict(target='before_rate',op='==',value='1/2')]),dict(metric='eligible_nonexcluded_recorded_response',constraints=[dict(target='after_rate',op='>=',value='0')])])
def key(x):return tuple(x['eligible_unknown_counts'])
def lab(x):return 'undefined' if x is None else 'pass' if x else 'fail'
def oracle(q):
 spec=q['coupled_request'];waves=[w['records'] for w in spec['waves']];shared=set(spec['shared_unknown_ids'])
 unknown=[[r['id'] for r in w if r['eligibility']=='unknown'] for w in waves]
 choices=[list(itertools.chain.from_iterable(itertools.combinations(ids,n) for n in range(len(ids)+1))) for ids in unknown]
 out=defaultdict(lambda:dict(joint=Counter(),metric=[Counter(),Counter()],patterns=Counter(),den=[]))
 for a,b in itertools.product(*choices):
  if any((i in a)!=(i in b) for i in shared):continue
  k=(len(set(a)&shared),len(set(a)-shared),len(set(b)-shared));r=out[k];groups=[];den=[]
  for j,m in enumerate(q['metrics']):
   rates=[]
   for w,selected in zip(waves,(a,b)):
    eligible=[x for x in w if (x['eligibility']=='eligible' or x['id'] in selected) and (not m['metric'].startswith('invited_') or x['invited'])]
    n=sum(x['invited'] and (x['response_status']=='complete' or ('nonexcluded' in m['metric'] and x['response_status']=='partial')) for x in eligible)
    den.append(len(eligible));rates.append(Fraction(n,len(eligible)) if eligible else None)
   if None in rates:g=None
   else:
    vals=dict(before_rate=rates[0],after_rate=rates[1],change=rates[1]-rates[0]);g=all({'==':vals[z['target']]==Fraction(z['value']),'<':vals[z['target']]<Fraction(z['value']),'>':vals[z['target']]>Fraction(z['value']),'<=':vals[z['target']]<=Fraction(z['value']),'>=':vals[z['target']]>=Fraction(z['value'])}[z['op']] for z in m['constraints'])
   groups.append(g);r['metric'][j][lab(g)]+=1
  joint=None if None in groups else all(groups);r['joint'][lab(joint)]+=1;r['patterns'][tuple(v>0 for v in den)]+=1;r['den'].append(den)
 return out
class Tests(unittest.TestCase):
 def test_falsifier(self):
  a=M.audit(pin(fixture()));b=M.audit(pin(fixture(True)))
  self.assertEqual(a['joint_counts']['pass'],2);self.assertEqual(b['joint_counts']['pass'],2)
  self.assertEqual([x['eligible_unknown_counts'][0] for x in a['strata'] if x['joint_counts']['pass']],[0,2])
  self.assertEqual([x['eligible_unknown_counts'][0] for x in b['strata'] if x['joint_counts']['pass']],[0,1])
 def test_oracle(self):
  rng=random.Random(20270101)
  for _ in range(12):
   q=fixture();s=q['coupled_request'];s['shared_unknown_ids']=['synthetic-a'] if rng.randrange(2) else []
   for w in s['waves']:
    for r in w['records'][2:]:
     r['invited']=bool(rng.randrange(2));r['response_status']=rng.choice(['complete','none','partial']) if r['invited'] else 'none'
   expected=oracle(q);got=M.audit(pin(q));self.assertEqual({key(x) for x in got['strata']},set(expected))
   for x in got['strata']:
    w=expected[key(x)];self.assertEqual(x['joint_counts'],{k:w['joint'][k] for k in M.LABELS})
    self.assertEqual([m['counts'] for m in x['metric_counts']],[{k:c[k] for k in M.LABELS} for c in w['metric']])
    self.assertEqual({tuple(z['denominator_positive']):z['assignment_count'] for z in x['denominator_patterns']},w['patterns'])
    for j,b in enumerate(x['denominator_bounds']):self.assertEqual((b['minimum'],b['maximum']),(min(v[j] for v in w['den']),max(v[j] for v in w['den'])))
 def test_undefined_no_variables(self):
  q=fixture();s=q['coupled_request'];s['roster_ids']=['a'];s['shared_unknown_ids']=['a']
  for w in s['waves']:w['records']=[row('a',r='complete')]
  r=M.audit(pin(q));self.assertEqual(r['strata'][0]['joint_counts']['undefined'],1)
  s['shared_unknown_ids']=[]
  for w in s['waves']:w['records'][0]['eligibility']='eligible'
  r=M.audit(pin(q));self.assertEqual(r['assignment_count'],1);self.assertEqual(len(r['strata']),1)
 def test_refuse(self):
  q=pin(fixture());q['joint_stdout_sha256']='0'*64;r=call(P/'profile.py',q);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
  for raw in (b'{"x":1}',b'{"x":"a","x":"b"}',b'\xff',b'{}',b' '*(M.MAX_INPUT+1)):
   r=call(P/'profile.py',raw);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
 def test_cap(self):
  q=fixture();rows=[row(f'a{i}',r='complete' if i%2 else 'none') for i in range(12)]
  s=q['coupled_request'];s['roster_ids']=[r['id'] for r in rows];s['shared_unknown_ids']=s['roster_ids'][:]
  for w in s['waves']:w['records']=copy.deepcopy(rows)
  r=M.audit(pin(q));self.assertEqual(r['assignment_count'],4096);self.assertEqual(len(r['strata']),13)
  self.assertEqual(r['strata'][6]['assignment_count'],924)
 def test_marker(self):
  for rel,_,_ in M.PINS:
   with tempfile.TemporaryDirectory() as tmp:
    root=pathlib.Path(tmp);shutil.copytree(M.ROOT/'portable_lattice',root/'portable_lattice');mark=root/'marker'
    (root/rel).write_text("from pathlib import Path\nPath("+repr(str(mark))+").write_text('bad')\n")
    r=call(root/'portable_lattice/l10/eligibility-count-profile/profile.py',{});self.assertEqual(r.returncode,2);self.assertFalse(mark.exists());self.assertEqual(r.stdout,b'')
 def test_cli(self):
  q=pin(fixture());r=call(P/'profile.py',q);self.assertEqual(r.returncode,0);self.assertEqual(r.stdout,M.E.canon(M.audit(q))+b'\n');self.assertNotIn(b'synthetic-',r.stdout)
 def test_125_strata(self):
  q=fixture();rows=[row(f'x{i}',r='complete' if i%2 else 'none') for i in range(8)]
  spec=q['coupled_request'];spec['roster_ids']=[r['id'] for r in rows];spec['shared_unknown_ids']=spec['roster_ids'][:4]
  for w in spec['waves']:w['records']=copy.deepcopy(rows)
  r=M.audit(pin(q));self.assertEqual(r['variable_counts'],[4,4,4]);self.assertEqual(r['stratum_count'],125);self.assertEqual(r['assignment_count'],4096)
  middle=next(x for x in r['strata'] if x['eligible_unknown_counts']==[2,2,2]);self.assertEqual(middle['assignment_count'],216)
 def test_metric_specific_undefined(self):
  q=fixture();s=q['coupled_request'];s['roster_ids']=['a'];s['shared_unknown_ids']=[]
  for w in s['waves']:w['records']=[row('a','eligible',False,'none')]
  r=M.audit(pin(q))['strata'][0]
  self.assertEqual(r['joint_counts']['undefined'],1);self.assertEqual(r['denominator_patterns'][0]['denominator_positive'],[False,False,True,True])
  self.assertEqual(r['metric_counts'][1]['counts']['pass'],1)
 def test_order_and_stale_nested(self):
  q=fixture();q['coupled_request']['shared_unknown_ids']=['synthetic-a']
  a=M.audit(pin(q))
  for w in q['coupled_request']['waves']:w['records'].reverse()
  b=M.audit(pin(q));self.assertEqual(a['strata'],b['strata'])
  x=pin(fixture());x['joint_request']['metrics'][1]['receipt_sha256']='0'*64
  self.assertEqual(call(P/'profile.py',x).returncode,2)
if __name__=='__main__':unittest.main()
