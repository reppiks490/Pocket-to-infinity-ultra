import unittest,hashlib,json,sys,subprocess,copy,pathlib,tempfile,shutil
from fractions import Fraction
ROOT=pathlib.Path(__file__).resolve().parents[3]
P=pathlib.Path(__file__).resolve().parent
S=P/'decimal_admission.py'
PATHS={'B':'portable_lattice/l10/joint-feasibility/joint_feasibility.py','C':'portable_lattice/l10/multi-metric-joint/multi_metric.py','F':'portable_lattice/l10/eligibility-count-profile/profile.py','G':'portable_lattice/l10/conditional-rate-support/conditional_support.py','H':'portable_lattice/l10/conditional-pair-membership/membership.py'}
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def cli(path,q=None,raw=None,root=ROOT):
 return subprocess.run([sys.executable,'-I','-B',str(path)],cwd=root,input=canon(q) if raw is None else raw,capture_output=True,timeout=90)
def produce(stage,q):
 p=cli(ROOT/PATHS[stage],q);assert p.returncode==0,p.stderr;return p.stdout
def row(i,e='eligible',inv=True,r='none'):return dict(id=i,eligibility=e,invited=inv,response_status=r)
def build(n=1,limits=((0,12),(0,12),(0,12)),targets=None,proposals=None,undefined=False):
 rows=[row('fixed-'+str(i),inv=not undefined) for i in range(n)]
 if not undefined:
  before=rows+[row('bit','unknown',True,'none')];after=rows+[row('bit','unknown',True,'complete')];shared=['bit']
 else:before=after=rows;shared=[]
 s=dict(roster_ids=[x['id'] for x in before],shared_unknown_ids=shared,waves=[dict(wave_id='before',records=before),dict(wave_id='after',records=after)])
 metrics=[dict(metric='invited_eligible_complete',constraints=[dict(target='after_rate',op='>=',value='0')]),dict(metric='eligible_nonexcluded_recorded_response',constraints=[dict(target='change',op='>=',value='0')])]
 for m in metrics:m['receipt_sha256']=sha(produce('B',dict(coupled_request=s,metric=m['metric'],constraints=m['constraints'])))
 c=dict(coupled_request=s,metrics=metrics);f=dict(joint_request=c,joint_stdout_sha256=sha(produce('C',c)))
 g=dict(profile_request=f,profile_stdout_sha256=sha(produce('F',f)),eligibility_count_intervals=[dict(minimum=a,maximum=b) for a,b in limits])
 v=str(Fraction(1,n+1));targets=targets if targets is not None else [['0',v],['0','0'],[v,v]]
 h=dict(conditional_request=g,conditional_stdout_sha256=sha(produce('G',g)),target_pairs=targets)
 return dict(pair_request=h,pair_stdout_sha256=sha(produce('H',h)),decimal_proposals=proposals if proposals is not None else [None]*len(targets))
def run(q):
 p=cli(S,q);assert p.returncode==0,p.stderr;return json.loads(p.stdout)
class Tests(unittest.TestCase):
 def test_exact_finite_and_joint_hole(self):
  q=build(proposals=[['0','0.5'],['-0','+0.000'],['0.50','0.500']]);r=run(q)
  self.assertEqual([x['admission_status'] for x in r['queries']],['membership_withheld','admitted_exact_decimal_pair','admitted_exact_decimal_pair'])
  self.assertTrue(all(x['decimal_pair_exact'] for x in r['queries']))
 def test_nonterminating_rounded(self):
  q=build(2,proposals=[None,['0','0'],['0.33333333','0.33333334']]);r=run(q)
  self.assertEqual(r['queries'][2]['admission_status'],'not_finitely_representable')
  self.assertFalse(r['queries'][2]['decimal_pair_exact'])
  self.assertTrue(r['queries'][1]['admitted'])
 def test_missing_and_finite_mismatch(self):
  q=build(proposals=[None,None,['0.49','0.5']]);r=run(q)
  self.assertEqual(r['queries'][1]['admission_status'],'proposal_missing')
  self.assertEqual(r['queries'][2]['admission_status'],'decimal_mismatch')
 def test_empty_undefined(self):
  q=build(limits=((2,2),(0,0),(0,0)),proposals=[['0','0.5'],['0','0'],['0.5','0.5']]);r=run(q)
  self.assertEqual(r['pair_model_status'],'empty_condition');self.assertEqual(r['admitted_pair_count'],0)
  q=build(undefined=True,targets=[['0','0']],proposals=[['0','0']]);r=run(q)
  self.assertEqual(r['pair_model_status'],'joint_undefined_only');self.assertEqual(r['admitted_pair_count'],0)
 def test_lexical_limit_and_query_cap(self):
  targets=[['0','0'],['1/2','1/2'],['0','1/2'],['1/2','0'],['1','1'],['-1','-1'],['1/3','0'],['0','-1']]
  proposals=[['0','0'],['0.5'+'0'*31,'0.50'],None,None,None,None,None,None]
  r=run(build(targets=targets,proposals=proposals));self.assertEqual(r['query_count'],8);self.assertTrue(r['queries'][1]['admitted'])
 def test_refusals(self):
  q=build();cases=[dict(q,pair_stdout_sha256='0'*64),dict(q,decimal_proposals=[]),dict(q,extra=0)]
  for value in ('1/2','0.5e0','0.5'+'0'*32,0.5,True,'NaN','.5'):
   cases.append(dict(q,decimal_proposals=[None,None,[value,'0.5']]))
  for x in cases:
   p=cli(S,x);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for raw in (b'{"x":1,"x":1}',b'{"x":NaN}',b'\xff'):
   p=cli(S,raw=raw);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_exact_basis_oracle(self):
  for n in (1,2,3,4,5,7,9,15):
   f=Fraction(1,n+1);finite=(f*10**32).denominator==1
   q=build(n,targets=[[str(f),str(f)]])
   r=run(q);self.assertEqual(r['queries'][0]['finitely_representable'],finite)
   self.assertEqual(r['queries'][0]['membership_status'],'joint_member')
 def test_no_echo(self):
  q=build(proposals=[None,None,['0.500000001','0.5']]);p=cli(S,q)
  self.assertEqual(p.returncode,0);self.assertNotIn(b'0.500000001',p.stdout)
  self.assertNotIn(b'fixed-0',p.stdout)
 def test_dependency_tamper(self):
  q=build();pins=json.loads((P/'SOURCE_PINS.json').read_text())
  with tempfile.TemporaryDirectory() as d:
   root=pathlib.Path(d)
   for x in pins:
    f=root/x['path'];f.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/x['path'],f)
   out=root/S.relative_to(ROOT);out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(S,out)
   for x in pins:
    f=root/x['path'];raw=f.read_bytes();f.write_bytes(raw+b'\n# benign mismatch\n')
    p=cli(out,q,root=root);self.assertEqual((p.returncode,p.stdout),(2,b''));f.write_bytes(raw)
if __name__=='__main__':unittest.main()
