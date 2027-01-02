from pathlib import Path
from fractions import Fraction
from collections import Counter
import copy,hashlib,json,random,shutil,subprocess,sys,tempfile,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[3];CLI=P/'slice_e7.py'
C=ROOT/'portable_lattice/l12/cross-horizon-joint/cross_horizon.py'
J=ROOT/'portable_lattice/l12/three-wave-common-support/three_common.py'
A=ROOT/'portable_lattice/l06/observed-frontier/observed_frontier.py';D=ROOT/'portable_lattice/l06/paired-outcome-denominators/denominators.py';I=ROOT/'portable_lattice/l06/paired-discordance/discordance.py'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=180)
def digest(p,q):
 r=call(p,q);assert r.returncode==0,r.stderr;return hashlib.sha256(r.stdout).hexdigest()
def ordinary(rows):
 a=dict(required_columns=[],candidates=[dict(column='left_outcome',cost=0),dict(column='right_outcome',cost=0)],strata=[dict(stratum_id='triple_common',minimum_complete=0,rows=rows)])
 d=dict(frontier_request=a,frontier_stdout_sha256=digest(A,a),analyses=[dict(analysis_id=x,outcome_column=x+'_outcome',optional_columns=[x+'_outcome']) for x in ('left','right')])
 i=dict(denominator_request=d,denominator_stdout_sha256=digest(D,d),weights=[dict(stratum_id='triple_common',weight=1)])
 return dict(request=i,stdout_sha256=digest(I,i))
def make(tr,negative=False,fourth=False):
 ids=['hidden-synthetic-'+str(i) for i in range(len(tr))];waves=['w0','w1','w2']+(['w3'] if fourth else []);records=[dict(id=i,wave=w,eligible=x!='I',observed=x=='O') for i,v in zip(ids,tr) for w,x in zip(waves,v) if x!='U']
 c=dict(coupled_request=dict(panel=dict(baseline_roster=ids,later_waves=waves,selected_waves=waves,records=records),equality_groups=[]),targets=[dict(wave=w,mode='repeat',measure='eligible_count',op='==' if negative and j==0 else '>=',value='65' if negative and j==0 else '0') for j,w in enumerate(waves)])
 j=dict(joint_request=c,joint_stdout_sha256=digest(C,c),target_indices=[0,1,2])
 q=dict(panel_request=j,panel_stdout_sha256=digest(J,j),compatibility={'mode':'fully_reported_three_wave_common_to_adjacent_pairs'},ordinary_pairs=None)
 selected=[v for _,v in sorted(zip(ids,tr)) if all(x!='I' for x in v[:3])]
 if selected and not negative and not fourth and not any('U' in v for v in tr):
  q['ordinary_pairs']=[ordinary([dict(left_outcome=v[k]=='O',right_outcome=v[k+1]=='O') for v in selected]) for k in (0,1)]
 return q
class Tests(unittest.TestCase):
 def good(self,q):
  p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''));self.assertNotIn(b'hidden-synthetic-',p.stdout);return json.loads(p.stdout)
 def bad(self,q):
  p=call(CLI,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def check(self,tr):
  r=self.good(make(tr));common=[v for v in tr if 'I' not in v]
  if not common:self.assertEqual(r['actual_families'],['L12']);self.assertIsNone(r['adjacent_pairs']);return r
  self.assertEqual(r['actual_families'],['L12','L06']);self.assertEqual(r['common_eligible_count'],len(common))
  for k,pr in enumerate(r['adjacent_pairs']):
   c=Counter((v[k],v[k+1]) for v in common);want={a+b:c[x,y] for a,x in [('t','O'),('f','M')] for b,y in [('t','O'),('f','M')]}
   self.assertEqual(pr['cells'],want);self.assertEqual(pr['denominator'],len(common));self.assertEqual(pr['signed_difference'],str(Fraction(c['M','O']-c['O','M'],len(common))))
  return r
 def test_pairwise_not_triple(self):
  a=self.check(['III','IOO','OIO','OOI']);b=self.check(['OOO','OII','IOI','IIO']);self.assertEqual(a['pairwise_eligible_counts'],b['pairwise_eligible_counts']);self.assertEqual((a['common_eligible_count'],b['common_eligible_count']),(0,1))
 def test_mixed_observed(self):
  a=self.check(['OMO','OOI','IOO']);self.assertEqual([x['signed_difference'] for x in a['adjacent_pairs']],['-1','1']);self.assertEqual(a['pairwise_eligible_counts'],[2,1,2])
 def test_unknown_false_extra_and_empty(self):
  for tr,kw,why in [(['UOO'],{},'withheld_unknown_selected_cells'),(['OOO'],{'negative':True},'withheld_original_conjunction'),(['OOOO'],{'fourth':True},'withheld_nonmatching_three_wave_model'),([],{},'withheld_zero_triple_common')]:
   r=self.good(make(tr,**kw));self.assertEqual(r['classification'],why);self.assertEqual(r['actual_families'],['L12']);self.assertIsNone(r['adjacent_pairs'])
 def test_wrong_rebound_projection(self):
  q=make(['OMO','OOI','IOO']);q['ordinary_pairs'][0]=ordinary([dict(left_outcome=True,right_outcome=False),dict(left_outcome=True,right_outcome=True)]);self.bad(q)
  q=make(['OMO']);q['ordinary_pairs'].reverse();self.bad(q)
  q=make(['III']);q['ordinary_pairs']=[ordinary([]),ordinary([])];self.bad(q)
 def test_stale_and_shape(self):
  q=make(['OMO']);z=copy.deepcopy(q);z['panel_stdout_sha256']='0'*64;self.bad(z);z=copy.deepcopy(q);z['ordinary_pairs'][1]['stdout_sha256']='0'*64;self.bad(z);z=copy.deepcopy(q);z['ordinary_pairs'][0]['request']['weights'][0]['weight']=True;self.bad(z);self.bad(b'{"panel_request":{},"panel_request":{}}')
 def test_seeded_and_max(self):
  rng=random.Random(120607)
  for _ in range(6):self.check([''.join(rng.choice('OMI') for j in range(3)) for i in range(rng.randrange(8))])
  self.check(['OMO','OOI','IOO','MMM']*16)
 def test_ten_dependency_gates(self):
  q=make(['OMO']);deps=json.loads((P/'SOURCE_PINS.json').read_text())['files'];self.assertEqual(len(deps),10)
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for dep in deps:
    x=root/dep['path'];x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/dep['path'],x)
   for dep in deps:
    x=root/dep['path'];b=x.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';x.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));x.write_bytes(b)
if __name__=='__main__':unittest.main()
