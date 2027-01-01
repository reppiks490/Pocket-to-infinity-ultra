import collections,copy,hashlib,itertools,json,operator,subprocess,sys,tempfile,unittest
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent; L=P.parent; CLI=P/'adjacency.py'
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
K=L/'conditional-denominator-domains/domains.py';E=L/'one-bit-sensitivity/sensitivity.py'
def wrap(k):
 f=k['request']['profile_request'];e=dict(joint_request=f['joint_request'],joint_stdout_sha256=f['joint_stdout_sha256'])
 return dict(k_request=k,k_stdout_sha256=sha(get(K,k)),e_stdout_sha256=sha(get(E,e)))
def boundary_model():
 rows=[row('fixed','eligible',True,'complete'),row('a','unknown',True,'complete'),row('b','unknown',False),row('c','unknown',False)]
 return dict(roster_ids=[r['id'] for r in rows],shared_unknown_ids=['a','b','c'],waves=[dict(wave_id='before',records=rows),dict(wave_id='after',records=copy.deepcopy(rows))])
def boundary_metrics():
 return [dict(metric='invited_eligible_complete',constraints=[dict(target='change',op='>=',value='0')]),dict(metric='eligible_complete',constraints=[dict(target='change',op='>=',value='0')])]
def boundary_q(side):
 d=[rng(0,5000) for _ in range(4)];d[0 if side==0 else 2]=rng(1,1 if side==0 else 2)
 return wrap(bind(boundary_model(),boundary_metrics(),[rng(0,12)]*3,[d]))
def oracle(q):
 k=q['k_request'];g=k['request'];c=g['profile_request']['joint_request'];s=c['coupled_request'];sh=set(s['shared_unknown_ids']);waves=[w['records'] for w in s['waves']]
 unknown=[[r['id'] for r in w if r['eligibility']=='unknown'] for w in waves];subsets=[]
 for u in unknown:subsets.append([frozenset(t) for n in range(len(u)+1) for t in itertools.combinations(u,n)])
 cases={};op={'<':operator.lt,'<=':operator.le,'==':operator.eq,'>=':operator.ge,'>':operator.gt}
 for a,b in itertools.product(*subsets):
  if a&sh!=b&sh:continue
  den=[];flags=[]
  for m in c['metrics']:
   rr=[]
   for records,selected in zip(waves,(a,b)):
    eligible=[r for r in records if (r['eligibility']=='eligible' or r['id'] in selected) and (not m['metric'].startswith('invited_') or r['invited'])]
    den.append(len(eligible));num=sum(r['invited'] and (r['response_status']=='complete' or ('nonexcluded' in m['metric'] and r['response_status']=='partial')) for r in eligible)
    rr.append(Fraction(num,len(eligible)) if eligible else None)
   if None in rr:flags.append(None)
   else:
    vals=dict(before_rate=rr[0],after_rate=rr[1],change=rr[1]-rr[0]);flags.append(all(op[t['op']](vals[t['target']],Fraction(t['value'])) for t in m['constraints']))
  label='undefined' if None in flags else 'pass' if all(flags) else 'fail'
  cardinality=(len(a&sh),len(a-sh),len(b-sh))
  if not all(z['minimum']<=n<=z['maximum'] for z,n in zip(g['eligibility_count_intervals'],cardinality)):state=(-1,'outside')
  else:state=(sum(1<<i for i,d in enumerate(k['domains']) if all(z['minimum']<=n<=z['maximum'] for z,n in zip(d,den))),label)
  cases[(a,b)]=state
 hist=collections.Counter()
 for (a,b),state in cases.items():
  for (aa,bb),state2 in cases.items():
   if not (a<=aa and b<=bb):continue
   da,db=aa-a,bb-b
   if len(da)==len(db)==1 and da==db and da<=sh:kind='shared'
   elif len(da)==1 and not db and not da&sh:kind='before_occurrence'
   elif len(db)==1 and not da and not db&sh:kind='after_occurrence'
   else:continue
   hist[(kind,state,state2)]+=1
 return collections.Counter(cases.values()),hist
def check(q):
 out=json.loads(get(CLI,q));nodes,hist=oracle(q)
 assert {tuple(x['state']):x['node_count'] for x in out['nodes']}==dict(nodes)
 assert {(x['variable_kind'],tuple(x['from']),tuple(x['to'])):x['edge_count'] for x in out['edges']}==dict(hist)
 assert out['edge_count']==sum(hist.values())
 return out
def crossing(out):return sum(x['edge_count'] for x in out['edges'] if x['from'][0]!=x['to'][0])
class Tests(unittest.TestCase):
 def test_equal_node_margins_different_crossings(self):
  a=check(boundary_q(0));b=check(boundary_q(1));self.assertEqual(a['nodes'],b['nodes']);self.assertEqual((a['edge_count'],b['edge_count'],crossing(a),crossing(b)),(12,12,4,6));self.assertEqual(a['e_unconditional_joint_transition'],b['e_unconditional_joint_transition'])
 def test_outside_mask_zero_and_undefined(self):
  s=model();s['roster_ids']=['x','y'];s['shared_unknown_ids']=['x','y']
  for w in s['waves']:w['records']=[row('x','unknown',True,'complete'),row('y','unknown',False)]
  m=boundary_metrics()
  q=wrap(bind(s,m,[rng(0,1),rng(0,0),rng(0,0)],[TWO]))
  r=check(q);states={tuple(x['state']) for x in r['nodes']};self.assertIn((-1,'outside'),states);self.assertIn((0,'undefined'),states);self.assertIn((0,'pass'),states)
 def test_occurrence_kinds(self):
  s=boundary_model();s['shared_unknown_ids']=['a'];q=wrap(bind(s,boundary_metrics(),[rng(0,12)]*3,[ALL]));r=check(q)
  self.assertEqual(r['variable_counts'],{'shared':1,'before_occurrence':2,'after_occurrence':2});self.assertEqual(r['edge_count'],80)
 def test_zero_edges_and_failures(self):
  s=boundary_model();s['roster_ids']=['fixed'];s['shared_unknown_ids']=[]
  for w in s['waves']:w['records']=[row('fixed','eligible',True,'complete')]
  q=wrap(bind(s,boundary_metrics(),[rng(0,12)]*3,[ALL]));r=check(q);self.assertEqual(r['edge_count'],0)
  for key in ('k_stdout_sha256','e_stdout_sha256'):
   z=copy.deepcopy(q);z[key]='0'*64;r=run(CLI,z);self.assertEqual((r.returncode,r.stdout),(2,b''))
  for raw in (b'{"k_request":{},"k_request":{}}',b'\xff',b'{"x":1.2}'):
   r=run(CLI,raw);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_4096_nodes_and_24576_edges(self):
  s=boundary_model();s['roster_ids']=['private_synth_'+str(i) for i in range(12)];s['shared_unknown_ids']=s['roster_ids']
  for w in s['waves']:w['records']=[row(i,'unknown',True,'complete') for i in s['roster_ids']]
  q=wrap(bind(s,boundary_metrics(),[rng(0,12)]*3,[ALL]));raw=get(CLI,q);r=json.loads(raw)
  self.assertEqual((r['node_count'],r['edge_count']),(4096,24576));self.assertNotIn(b'private_synth_',raw);self.assertNotIn(b'1/2',raw)
 def test_fail_state_and_covered_zero_distinct(self):
  q=wrap(bind(model(),window=[rng(0,2),rng(0,0),rng(0,0)],domains=[TWO,ONE]));r=check(q)
  self.assertTrue(any(x['state'][1]=='fail' for x in r['nodes']))
  self.assertTrue(any(x['state'][0]==0 for x in r['nodes']))
  self.assertEqual(r['outside_condition_count'],0)
 def test_all_nine_literal_dependencies(self):
  import shutil
  q=boundary_q(0);relatives=["conditional-denominator-domains/domains.py","conditional-rate-support/conditional_support.py","eligibility-count-profile/profile.py","one-bit-sensitivity/sensitivity.py","bounds/eligibility_bounds.py","coupled-wave-bounds/coupled_bounds.py","joint-feasibility/joint_feasibility.py","multi-metric-joint/multi_metric.py","survey_flow.py"]
  with tempfile.TemporaryDirectory() as td:
   root=Path(td)/'portable_lattice/l10';cli=root/P.name/CLI.name;cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for rel in relatives:
    p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(L/rel,p)
   (root/'unrelated.py').write_text('# inert unrelated source\n')
   self.assertEqual(get(cli,q),get(CLI,q))
   for rel in relatives:
    p=root/rel;b=p.read_bytes();p.write_bytes(bytes([b[0]^1])+b[1:]);z=run(cli,q);self.assertEqual((z.returncode,z.stdout),(2,b''));p.write_bytes(b)
   for rel in relatives:
    p=root/rel;b=p.read_bytes();p.unlink();z=run(cli,q);self.assertEqual((z.returncode,z.stdout),(2,b''));p.write_bytes(b)
if __name__=='__main__':unittest.main()
