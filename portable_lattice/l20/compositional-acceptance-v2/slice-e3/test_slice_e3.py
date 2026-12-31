"""Independent small direct state/edge oracle, no producer dispatch from input."""
import copy,hashlib,itertools,json,subprocess,sys,unittest,random,tempfile,shutil
from collections import Counter
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];CLI=HERE/'slice_e3.py'
E2=ROOT/'portable_lattice/l20/compositional-acceptance-v2/slice-e2/slice_e2.py'
SENS=ROOT/'portable_lattice/l10/one-bit-sensitivity/sensitivity.py'
SB=ROOT/'portable_lattice/l10/joint-feasibility/joint_feasibility.py';SC=ROOT/'portable_lattice/l10/multi-metric-joint/multi_metric.py';PC=ROOT/'portable_lattice/l12/cross-horizon-joint/cross_horizon.py'
def canon(q):return json.dumps(q,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=120)
def invoke(p,q):
 x=call(p,q);assert x.returncode==0 and not x.stderr,(p,x.stderr);return json.loads(x.stdout),sha(x.stdout)
def row(i,e,inv,s):return dict(id=i,eligibility=e,invited=inv,response_status=s)
def spec(rows1=None,rows2=None,shared=None):
 a=[row('secret-complete','eligible',True,'complete'),row('secret-none','eligible',True,'none'),row('secret-partial','unknown',True,'partial')]
 before=copy.deepcopy(a if rows1 is None else rows1);after=copy.deepcopy(a if rows2 is None else rows2)
 return dict(roster_ids=sorted({x['id'] for x in before+after}),waves=[dict(wave_id='w1',records=before),dict(wave_id='w2',records=after)],shared_unknown_ids=['secret-partial'] if shared is None else shared)
def metric(m,target,v,op='=='):return dict(metric=m,constraints=[dict(target=target,op=op,value=v)])
def tgt(w,measure,v,mode='repeat',op='=='):return dict(wave=w,mode=mode,measure=measure,op=op,value=v)
def binding(s,p_targets=None,groups=None):
 gs=groups if groups is not None else [metric('eligible_complete','before_rate','1/3'),metric('eligible_nonexcluded_recorded_response','after_rate','2/3')]
 sr=dict(coupled_request=s,metrics=[dict(g,receipt_sha256=invoke(SB,dict(coupled_request=s,**g))[1]) for g in gs]);_,sh=invoke(SC,sr)
 records=[];waves=[w['wave_id'] for w in s['waves']]
 for w in s['waves']:
  for r in w['records']:
   if r['eligibility']=='unknown':continue
   e=r['eligibility']=='eligible';records.append(dict(id=r['id'],wave=w['wave_id'],eligible=e,observed=e and r['invited'] and r['response_status'] in ('complete','partial')))
 p=dict(coupled_request=dict(panel=dict(baseline_roster=s['roster_ids'],later_waves=waves,selected_waves=waves,records=records),
     equality_groups=[dict(group_id='g'+str(k),cells=[dict(id=i,wave=w) for w in waves]) for k,i in enumerate(s['shared_unknown_ids'])]),
     targets=p_targets if p_targets is not None else [tgt('w1','observed_count','1'),tgt('w2','eligible_count','2')])
 _,ph=invoke(PC,p)
 q=dict(survey_request=sr,survey_stdout_sha256=sh,panel_request=p,panel_stdout_sha256=ph,compatibility=dict(mode='eligible_recorded_response_as_panel_observed'))
 return outer(q)
def outer(q):
 _,eh=invoke(E2,q);_,lh=invoke(SENS,dict(joint_request=q['survey_request'],joint_stdout_sha256=q['survey_stdout_sha256']))
 return dict(common_request=q,common_stdout_sha256=eh,sensitivity_stdout_sha256=lh)
def cmp(x,op,y):return {'<':x<y,'<=':x<=y,'==':x==y,'>=':x>=y,'>':x>y}[op]
def label(x):return 'undefined' if x is None else 'pass' if x else 'fail'
LABELS=('pass','fail','undefined')
def oracle(q):
 s=q['survey_request'];p=q['panel_request'];sq=s['coupled_request'];waves=sq['waves'];ids=sq['roster_ids'];shared=sq['shared_unknown_ids'];u=[[(j,r['id']) for r in w['records'] if r['eligibility']=='unknown'] for j,w in enumerate(waves)]
 variables=[[(0,i),(1,i)] for i in shared]+[[c] for w in u for c in w if c[1] not in shared]
 cases={}
 for bits in itertools.product((False,True),repeat=len(variables)):
  on={c for v,b in zip(variables,bits) if b for c in v}
  es=[];os=[];cs=[]
  for j,w in enumerate(waves):
   er={r['id'] for r in w['records'] if r['eligibility']=='eligible' or (j,r['id']) in on}
   es.append(er);os.append({r['id'] for r in w['records'] if r['id'] in er and r['invited'] and r['response_status'] in ('partial','complete')});cs.append({r['id'] for r in w['records'] if r['id'] in er and r['invited'] and r['response_status']=='complete'})
  sg=[]
  for m in s['metrics']:
   den=[es[j]&{r['id'] for r in w['records'] if r['invited']} if m['metric'].startswith('invited_') else es[j] for j,w in enumerate(waves)]
   num=cs if m['metric'].endswith('_complete') else os
   a,b=[Fraction(len(num[j]),len(den[j])) if den[j] else None for j in range(2)]
   if a is None or b is None:sg.append(None)
   else:
    values=dict(before_rate=a,after_rate=b,change=b-a);sg.append(all(cmp(values[c['target']],c['op'],Fraction(c['value'])) for c in m['constraints']))
  pg=[]
  for t in p['targets']:
   j=[w['wave_id'] for w in waves].index(t['wave'])
   if t['mode']=='repeat':o,e=os[j],es[j]
   elif t['mode']=='by_horizon':o,e=set.union(*os[:j+1]),set.union(*es[:j+1])
   else:o,e=set.intersection(*os[:j+1]),set.intersection(*es[:j+1])
   val=Fraction(len(o)) if t['measure']=='observed_count' else Fraction(len(e)) if t['measure']=='eligible_count' else Fraction(len(o),len(e)) if e else None
   pg.append(None if val is None else cmp(val,t['op'],Fraction(t['value'])))
  a=None if None in sg else all(sg);b=None if None in pg else all(pg);c=None if a is None or b is None else a and b
  cases[bits]=(label(a),label(b),label(c))
 result=Counter()
 for bits,a in cases.items():
  for j,b in enumerate(bits):
   if b:continue
   other=bits[:j]+(True,)+bits[j+1:];z=cases[other];kind='shared' if len(variables[j])==2 else 'occurrence'
   for k in (kind,'all'):
    result[k,a[0],z[0],a[1],z[1]]+=1
 return result
class Test(unittest.TestCase):
 def verify(self,q):
  p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''));r=json.loads(p.stdout);want=oracle(q['common_request'])
  for kind,bucket in [('all',r['all_edges']),*r['by_variable_kind'].items()]:
   self.assertEqual(bucket['edge_count'],sum(v for k,v in want.items() if k[0]==kind))
   self.assertEqual({(x['survey_from'],x['survey_to'],x['panel_from'],x['panel_to']):x['edge_count'] for x in bucket['simultaneous_transitions']},{(a,b,c,d):want[kind,a,b,c,d] for a,b,c,d in itertools.product(LABELS,repeat=4)})
  self.assertNotIn(b'secret-',p.stdout);return r
 def test_aligned_opposite(self):
  a=self.verify(binding(spec(),[tgt('w1','observed_count','2'),tgt('w2','eligible_count','3')]))
  b=self.verify(binding(spec()));self.assertEqual(a['all_edges']['joint_transition']['fail']['pass'],1);self.assertEqual(b['all_edges']['joint_transition']['fail']['fail'],1)
  self.assertEqual(a['all_edges']['survey_transition'],b['all_edges']['survey_transition'])
 def test_undefined_no_variables(self):
  a=[row('secret-u','unknown',True,'partial')];self.verify(binding(spec(a,a,[]),[tgt('w1','eligible_ratio','0'),tgt('w2','eligible_count','1')]))
  b=[row('secret-f','eligible',False,'none')];r=self.verify(binding(spec(b,b,[])));self.assertEqual(r['all_edges']['edge_count'],0)
 def test_bad_receipts(self):
  q=binding(spec())
  for k in ('common_stdout_sha256','sensitivity_stdout_sha256'):
   z=copy.deepcopy(q);z[k]='0'*64;self.assertEqual(call(CLI,z).returncode,2)
 def test_seeded_tiny_oracle(self):
  rng=random.Random(840)
  for _ in range(8):
   rows=[]
   for w in range(2):
    rows.append([row('secret-'+str(i),rng.choice(['eligible','unknown','ineligible']),True,rng.choice(['complete','partial','none'])) for i in range(2)])
   shared=[i for i in ('secret-0','secret-1') if all(any(r['id']==i and r['eligibility']=='unknown' for r in w) for w in rows) and rng.randrange(2)]
   s=spec(rows[0],rows[1],shared)
   q=binding(s,[tgt('w1','observed_count','1',op='>='),tgt('w2','eligible_count','1',mode='continuous',op='>=')],[metric('eligible_complete','before_rate','1/2',op='>='),metric('eligible_nonexcluded_recorded_response','change','0',op='>=')])
   self.verify(q)
 def test_full_eight_unknown_bound(self):
  rows=[row('secret-'+str(i),'unknown',True,'partial') for i in range(4)]
  q=binding(spec(rows,rows,[]),[tgt('w1','eligible_count','0',op='>='),tgt('w2','observed_count','0',op='>=')],[metric('eligible_complete','before_rate','0'),metric('eligible_nonexcluded_recorded_response','after_rate','1')])
  r=self.verify(q);self.assertEqual(r['common_assignment_count'],256);self.assertEqual(r['all_edges']['edge_count'],1024);self.assertEqual(r['panel_standalone_completions_outside_compatible_subset'],6305)
 def test_explicit_mapping_refusal(self):
  q=binding(spec());z=copy.deepcopy(q);p=z['common_request']['panel_request'];p['coupled_request']['equality_groups']=[]
  z['common_request']['panel_stdout_sha256']=invoke(PC,p)[1]
  self.assertEqual(call(CLI,z).returncode,2)
  z=copy.deepcopy(q);z['common_request']['compatibility']={'mode':'infer'};self.assertEqual(call(CLI,z).returncode,2)
  # Valid receipts from a different survey model cannot serve same request.
  alt=binding(spec(shared=[]));z=copy.deepcopy(q);z['sensitivity_stdout_sha256']=alt['sensitivity_stdout_sha256'];self.assertEqual(call(CLI,z).returncode,2)
 def test_wire_exact_and_refusal(self):
  q=binding(spec());raw=canon(q);n=2*1024*1024+2048
  self.assertEqual(call(CLI,raw+b' '*(n-len(raw))).returncode,0)
  for raw in (raw+b' '*(n+1-len(raw)),b'{"common_request":{},"common_request":{}}',b'{"common_request":1}',b'\xff'):
   p=call(CLI,raw);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b'')
 def test_eleven_preactivation_gates(self):
  q=binding(spec());deps=['portable_lattice/l10/survey_flow.py','portable_lattice/l10/bounds/eligibility_bounds.py','portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py','portable_lattice/l10/joint-feasibility/joint_feasibility.py','portable_lattice/l10/multi-metric-joint/multi_metric.py','portable_lattice/l12/attrition.py','portable_lattice/l12/roster-retention-bounds/retention_bounds.py','portable_lattice/l12/coupled-retention/coupled_retention.py','portable_lattice/l12/cross-horizon-joint/cross_horizon.py','portable_lattice/l20/compositional-acceptance-v2/slice-e2/slice_e2.py','portable_lattice/l10/one-bit-sensitivity/sensitivity.py']
  with tempfile.TemporaryDirectory() as td:
   dst=Path(td);local=dst/CLI.relative_to(ROOT);local.parent.mkdir(parents=True);shutil.copyfile(CLI,local)
   for dep in deps:
    p=dst/dep;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/dep,p)
   for dep in deps:
    p=dst/dep;orig=p.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';p.write_bytes(marker+b' '*(len(orig)-len(marker)))
    r=call(local,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
    p.unlink();r=call(local,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));p.write_bytes(orig)
if __name__=='__main__':unittest.main(verbosity=2)
