import collections,copy,hashlib,itertools,json,operator,subprocess,sys,tempfile,unittest
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent; L=P.parent; CLI=P/'domains.py'
G=L/'conditional-rate-support/conditional_support.py';F=L/'eligibility-count-profile/profile.py';C=L/'multi-metric-joint/multi_metric.py';B=L/'joint-feasibility/joint_feasibility.py'
def cj(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(x):return hashlib.sha256(x).hexdigest()
def run(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=180)
def get(p,q):
 z=run(p,q);assert z.returncode==0 and not z.stderr,(z.returncode,z.stderr);return z.stdout
def row(i,e,inv=True,r='none'):return dict(id=i,eligibility=e,invited=inv,response_status=r)
def model(control=False):
 rows=[row('fixed_none','eligible'),row('unknown_a','unknown'),row('unknown_b','unknown')]
 after=copy.deepcopy(rows);after[1]['response_status']='complete';after[2]['response_status']='complete' if control else 'none'
 return dict(roster_ids=[r['id'] for r in rows],shared_unknown_ids=['unknown_a','unknown_b'],waves=[dict(wave_id='before',records=rows),dict(wave_id='after',records=after)])
def metrics():return [dict(metric='eligible_complete',constraints=[dict(target='change',op='>=',value='1/2')]),dict(metric='eligible_nonexcluded_recorded_response',constraints=[dict(target='after_rate',op='>=',value='0')])]
def rng(a,b):return dict(minimum=a,maximum=b)
ALL=[rng(0,5000)]*4;TWO=[rng(2,2)]*4;ONE=[rng(1,1)]*4
def bind(s,m=None,window=None,domains=None):
 c=dict(coupled_request=copy.deepcopy(s),metrics=copy.deepcopy(m if m is not None else metrics()))
 for v in c['metrics']:v['receipt_sha256']=sha(get(B,dict(coupled_request=s,metric=v['metric'],constraints=v['constraints'])))
 f=dict(joint_request=c,joint_stdout_sha256=sha(get(C,c)))
 g=dict(profile_request=f,profile_stdout_sha256=sha(get(F,f)),eligibility_count_intervals=window if window is not None else [rng(1,1),rng(0,0),rng(0,0)])
 return dict(request=g,stdout_sha256=sha(get(G,g)),domains=domains if domains is not None else [TWO,ALL])
def oracle(q):
 g=q['request'];c=g['profile_request']['joint_request'];s=c['coupled_request'];shared=set(s['shared_unknown_ids']);waves=[w['records'] for w in s['waves']]
 unknown=[[r['id'] for r in w if r['eligibility']=='unknown'] for w in waves];bits=[]
 for u in unknown:bits.append([set(t) for n in range(len(u)+1) for t in itertools.combinations(u,n)])
 op={'<':operator.lt,'<=':operator.le,'==':operator.eq,'>=':operator.ge,'>':operator.gt};cases=[]
 for a,b in itertools.product(*bits):
  if a&shared!=b&shared:continue
  k=(len(a&shared),len(a-shared),len(b-shared))
  if not all(t['minimum']<=v<=t['maximum'] for t,v in zip(g['eligibility_count_intervals'],k)):continue
  ds=[];rr=[];flags=[]
  for m in c['metrics']:
   rates=[]
   for w,selected in zip(waves,(a,b)):
    elig=[r for r in w if (r['eligibility']=='eligible' or r['id'] in selected) and (not m['metric'].startswith('invited_') or r['invited'])]
    ds.append(len(elig));num=sum(r['invited'] and (r['response_status']=='complete' or ('nonexcluded' in m['metric'] and r['response_status']=='partial')) for r in elig)
    rates.append(Fraction(num,len(elig)) if elig else None)
   if None in rates:flags.append(None);rr.append(None)
   else:
    values=dict(before_rate=rates[0],after_rate=rates[1],change=rates[1]-rates[0]);rr.append(values['change']);flags.append(all(op[t['op']](values[t['target']],Fraction(t['value'])) for t in m['constraints']))
  mask=sum(1<<i for i,d in enumerate(q['domains']) if all(t['minimum']<=n<=t['maximum'] for t,n in zip(d,ds)))
  cases.append((mask,tuple(ds),'undefined' if None in flags else 'pass' if all(flags) else 'fail',None if None in rr else tuple(rr)))
 return cases
def check(q):
 a=json.loads(get(CLI,q));cases=oracle(q);assert a['conditional_assignment_count']==len(cases)
 for z in a['masks']:
  rows=[v for v in cases if v[0]==z['mask']];sig=collections.defaultdict(list)
  for _,d,label,p in rows:sig[d].append((label,p))
  hist=collections.Counter(len({p for _,p in rows if p is not None}) for rows in sig.values())
  assert z['assignment_count']==len(rows) and z['joint_counts']=={k:sum(v[2]==k for v in rows) for k in ('pass','fail','undefined')}
  assert z['distinct_denominator_signatures']==len(sig)
  assert z['signature_pair_count_histogram']==[dict(distinct_defined_pairs=k,signature_count=n) for k,n in sorted(hist.items())]
  assert z['mixed_pass_fail_signatures']==sum({'pass','fail'}<={s for s,_ in v} for v in sig.values())
  assert z['distinct_defined_pairs']==len({p for _,_,_,p in rows if p is not None})
  assert z['signatures_with_zero_denominator']==sum(0 in d for d in sig)
  patterns=collections.Counter(tuple(x>0 for x in d) for _,d,_,_ in rows)
  assert z['denominator_positive_patterns']==[dict(denominator_positive=list(k),assignment_count=n) for k,n in sorted(patterns.items())]
  mass=collections.Counter()
  for v in sig.values():mass[len({p for _,p in v if p is not None})]+=len(v)
  assert z['signature_pair_assignment_mass']==[dict(distinct_defined_pairs=k,assignment_count=n) for k,n in sorted(mass.items())]
 assert a['distinct_defined_pairs']==len({p for _,_,_,p in cases if p is not None})
 for d in a['domain_projections']:
  rows=[v for v in cases if v[0]&(1<<d['domain_index'])]
  assert d['assignment_count']==len(rows)
  assert d['joint_counts']=={k:sum(v[2]==k for v in rows) for k in ('pass','fail','undefined')}
  assert d['distinct_defined_pairs']==len({p for _,_,_,p in rows if p is not None})
  assert d['distinct_denominator_signatures']==len({v[1] for v in rows})
 return a
class Tests(unittest.TestCase):
 def test_equal_denominators_different_support(self):
  a=check(bind(model()));b=check(bind(model(True)))
  x=a['masks'][3];y=b['masks'][3]
  self.assertEqual((x['assignment_count'],y['assignment_count'],x['distinct_denominator_signatures'],y['distinct_denominator_signatures']),(2,2,1,1))
  self.assertEqual((x['distinct_defined_pairs'],y['distinct_defined_pairs'],x['mixed_pass_fail_signatures'],y['mixed_pass_fail_signatures']),(2,1,1,0))
 def test_overlap_uncovered_and_nonadditive(self):
  s=model(True);s['waves'][0]['records']=copy.deepcopy(s['waves'][1]['records'])
  q=bind(s,window=[rng(0,2),rng(0,0),rng(0,0)],domains=[TWO,ONE]);a=check(q)
  self.assertEqual([m['assignment_count'] for m in a['masks']],[1,2,1,0])
  self.assertEqual(a['uncovered_assignment_count'],1)
  self.assertEqual(a['distinct_defined_pairs'],1);self.assertEqual(sum(m['distinct_defined_pairs'] for m in a['masks']),3)
 def test_zero_empty(self):
  s=model();s['roster_ids']=['x'];s['shared_unknown_ids']=[]
  for w in s['waves']:w['records']=[row('x','eligible',False)]
  m=metrics();m[0]['metric']='invited_eligible_complete'
  a=check(bind(s,m,[rng(0,0)]*3,[ALL]));b=check(bind(s,m,[rng(1,1),rng(0,0),rng(0,0)],[ALL]))
  self.assertEqual((a['status'],a['masks'][1]['signatures_with_zero_denominator'],b['status']),('joint_undefined_only',1,'empty_condition'))
 def test_fail_closed(self):
  q=bind(model())
  for mut in (lambda z:z.update(stdout_sha256='0'*64),lambda z:z.update(domains=[]),lambda z:z.update(domains=[ALL]*5),lambda z:z['domains'][0][0].update(minimum=5001),lambda z:z['domains'][0][0].update(minimum=True)):
   z=copy.deepcopy(q);mut(z);r=run(CLI,z);self.assertEqual((r.returncode,r.stdout),(2,b''))
  for raw in (b'{"request":{},"request":{}}',b'\xff',b'{"domains":1.0}'):
   r=run(CLI,raw);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_4096_cap_privacy(self):
  s=model();s['roster_ids']=['private_synth_'+str(i) for i in range(12)];s['shared_unknown_ids']=s['roster_ids']
  for w in s['waves']:w['records']=[row(i,'unknown',True,'complete') for i in s['roster_ids']]
  q=bind(s,window=[rng(0,12)]*3,domains=[ALL,TWO]);a=json.loads(get(CLI,q))
  self.assertEqual(a['conditional_assignment_count'],4096);self.assertEqual(a['masks'][3]['assignment_count'],66)
  out=cj(a)
  for forbidden in (b'private_synth_',b'1/2',b'denominator_signature_values',b'pair_values'):self.assertNotIn(forbidden,out)
 def test_all_literal_dependencies(self):
  import shutil
  q=bind(model());relatives=[
    "conditional-rate-support/conditional_support.py","eligibility-count-profile/profile.py",
    "one-bit-sensitivity/sensitivity.py","bounds/eligibility_bounds.py","coupled-wave-bounds/coupled_bounds.py",
    "joint-feasibility/joint_feasibility.py","multi-metric-joint/multi_metric.py","survey_flow.py"]
  with tempfile.TemporaryDirectory() as td:
   root=Path(td)/'portable_lattice/l10';cli=root/P.name/CLI.name;cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for rel in relatives:
    p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(L/rel,p)
   (root/'unrelated.py').write_text('# inert unrelated source\n')
   self.assertEqual(get(cli,q),get(CLI,q))
   for rel in relatives:
    p=root/rel;b=p.read_bytes();p.write_bytes(bytes([b[0]^1])+b[1:])
    z=run(cli,q);self.assertEqual((z.returncode,z.stdout),(2,b''));p.write_bytes(b)
   p=root/relatives[-1];p.unlink();z=run(cli,q);self.assertEqual((z.returncode,z.stdout),(2,b''))
 def test_unshared_and_invitation_sides(self):
  s=model();s['shared_unknown_ids']=['unknown_a'];s['waves'][0]['records'][2]['invited']=False
  m=metrics();m[0]['metric']='invited_eligible_complete'
  r=check(bind(s,m,[rng(0,12)]*3,[ALL,TWO,ONE,[rng(1,2)]*4]))
  self.assertEqual(r['conditional_assignment_count'],8);self.assertEqual(len(r['masks']),16)
if __name__=='__main__':unittest.main()
