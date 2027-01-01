from pathlib import Path
from fractions import Fraction
from collections import Counter
import copy,hashlib,json,random,shutil,subprocess,sys,tempfile,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[3];CLI=P/'slice_e5.py'
C=ROOT/'portable_lattice/l12/cross-horizon-joint/cross_horizon.py';G=ROOT/'portable_lattice/l12/common-eligible-denominators/common_eligible.py';H=ROOT/'portable_lattice/l12/common-eligible-discordance/discordance.py'
A=ROOT/'portable_lattice/l06/observed-frontier/observed_frontier.py';D=ROOT/'portable_lattice/l06/paired-outcome-denominators/denominators.py';I=ROOT/'portable_lattice/l06/paired-discordance/discordance.py'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=150)
def digest(p,q):
 r=call(p,q);assert r.returncode==0,r.stderr;return hashlib.sha256(r.stdout).hexdigest()
def known_projection(tr,indices):
 rows=[]
 for n in sorted(range(len(tr)),key=lambda i:'synthetic-hidden-'+str(i)):
  x={}
  for label,j in zip(('left_outcome','right_outcome'),indices):
   if tr[n][j]!='I':x[label]=tr[n][j]=='O'
  rows.append(x)
 return rows
def ordinary(rows):
 a=dict(required_columns=[],candidates=[dict(column='left_outcome',cost=0),dict(column='right_outcome',cost=0)],strata=[dict(stratum_id='known_panel',minimum_complete=0,rows=rows)])
 d=dict(frontier_request=a,frontier_stdout_sha256=digest(A,a),analyses=[dict(analysis_id='left',outcome_column='left_outcome',optional_columns=['left_outcome']),dict(analysis_id='right',outcome_column='right_outcome',optional_columns=['right_outcome'])])
 i=dict(denominator_request=d,denominator_stdout_sha256=digest(D,d),weights=[dict(stratum_id='known_panel',weight=1)])
 return i,digest(I,i)
def make(tr,indices=(0,1),mode='repeat',target_ratio=False):
 ids=['synthetic-hidden-'+str(i) for i in range(len(tr))];waves=['w0','w1'];records=[dict(id=i,wave=w,eligible=x!='I',observed=x=='O') for i,v in zip(ids,tr) for w,x in zip(waves,v) if x!='U']
 c=dict(coupled_request=dict(panel=dict(baseline_roster=ids,later_waves=waves,selected_waves=waves,records=records),equality_groups=[]),targets=[dict(wave=w,mode=(mode if j==0 else 'repeat'),measure='eligible_ratio' if target_ratio else 'observed_count',op='>=',value='0') for j,w in enumerate(waves)])
 g=dict(joint_request=c,joint_stdout_sha256=digest(C,c),target_indices=list(indices));h=dict(common_request=g,common_stdout_sha256=digest(G,g))
 q=dict(panel_request=h,panel_stdout_sha256=digest(H,h),compatibility={'mode':'fully_reported_repeat_panel_to_paired_discordance'},ordinary_request=None,ordinary_stdout_sha256=None)
 if not any('U' in v for v in tr) and mode=='repeat':
  q['ordinary_request'],q['ordinary_stdout_sha256']=ordinary(known_projection(tr,indices))
 return q
class Test(unittest.TestCase):
 def good(self,q):
  p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''));self.assertNotIn(b'synthetic-hidden-',p.stdout);return json.loads(p.stdout)
 def bad(self,q):
  p=call(CLI,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def check(self,tr,indices=(0,1)):
  r=self.good(make(tr,indices));self.assertEqual(r['actual_families'],['L12','L06'])
  rows=[(v[indices[0]],v[indices[1]]) for v in tr if v[indices[0]]!='I' and v[indices[1]]!='I'];c=Counter(rows)
  want=dict(oo=c['O','O'],om=c['O','M'],mo=c['M','O'],mm=c['M','M'])
  self.assertEqual(r['paired']['cells'],want);self.assertEqual(r['paired']['denominator'],len(rows))
  self.assertEqual(r['paired']['discordance_rate'],str(Fraction(sum(x!=y for x,y in rows),len(rows))) if rows else None)
  return r
 def test_equal_marginals_distinct_pairing(self):
  a=self.check(['OM','MO']);b=self.check(['OO','MM']);self.assertEqual(a['paired']['discordance_rate'],'1');self.assertEqual(b['paired']['discordance_rate'],'0');self.assertEqual(a['paired']['signed_difference'],b['paired']['signed_difference'])
 def test_disjoint_empty_and_reverse(self):
  a=self.check(['OI','IO']);self.assertIsNone(a['paired']['discordance_rate']);self.check([]);self.assertEqual(self.check(['OM'],(1,0))['paired']['signed_difference'],'1')
 def test_unknown_withheld_and_nonnull_refused(self):
  q=make(['OU','IO']);r=self.good(q);self.assertEqual(r['actual_families'],['L12']);self.assertIsNone(r['paired']);self.assertIsNone(r['projection_sha256'])
  q['ordinary_request'],q['ordinary_stdout_sha256']=ordinary([{'left_outcome':True}]);self.bad(q)
 def test_incompatible_rebound_projection(self):
  q=make(['OM','IO'])
  q['ordinary_request'],q['ordinary_stdout_sha256']=ordinary([{'left_outcome':True},{'right_outcome':True}]);self.bad(q)
  q=make(['OM','IO']);q['ordinary_request'],q['ordinary_stdout_sha256']=ordinary([{'left_outcome':True,'right_outcome':None},{'right_outcome':True}]);self.bad(q)
 def test_stale_digest_and_repeat_only(self):
  q=make(['OM']);z=copy.deepcopy(q);z['ordinary_stdout_sha256']='0'*64;self.bad(z);z=copy.deepcopy(q);z['panel_stdout_sha256']='0'*64;self.bad(z)
  self.bad(make(['OO'],mode='by_horizon'));self.bad(b'{"panel_request":{},"panel_request":{}}')
 def test_seeded_oracle_and_64_roster(self):
  rng=random.Random(120605)
  for _ in range(8):self.check([''.join(rng.choice('OMI') for j in range(2)) for i in range(rng.randrange(8))])
  self.check(['OM','IO','MO','OO']*16)
 def test_undefined_original_separate(self):
  r=self.good(make(['II'],target_ratio=True));self.assertIsNone(r['original_conjunction_satisfied']);self.assertEqual(r['actual_families'],['L12','L06']);self.assertIsNone(r['paired']['discordance_rate'])
 def test_ten_literal_dependency_gates(self):
  q=make(['OO']);deps=[C,G,H,A,D,I,ROOT/'portable_lattice/l12/attrition.py',ROOT/'portable_lattice/l12/roster-retention-bounds/retention_bounds.py',ROOT/'portable_lattice/l12/coupled-retention/coupled_retention.py',ROOT/'portable_lattice/l06/missingness.py']
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for dep in deps:
    x=root/dep.relative_to(ROOT);x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(dep,x)
   for dep in deps:
    x=root/dep.relative_to(ROOT);b=x.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';x.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));x.unlink()
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));x.write_bytes(b)
if __name__=='__main__':unittest.main()
