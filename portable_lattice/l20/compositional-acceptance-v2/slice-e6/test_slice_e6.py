from pathlib import Path
from collections import Counter
from fractions import Fraction
import copy,hashlib,itertools,json,random,shutil,subprocess,sys,tempfile,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[3];CLI=P/'slice_e6.py'
C=ROOT/'portable_lattice/l12/cross-horizon-joint/cross_horizon.py';G=ROOT/'portable_lattice/l12/common-eligible-denominators/common_eligible.py';H=ROOT/'portable_lattice/l12/common-eligible-discordance/discordance.py'
A=ROOT/'portable_lattice/l06/observed-frontier/observed_frontier.py';D=ROOT/'portable_lattice/l06/paired-outcome-denominators/denominators.py';I=ROOT/'portable_lattice/l06/paired-discordance/discordance.py';J=ROOT/'portable_lattice/l06/paired-unknown-sensitivity/sensitivity.py'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=180)
def digest(p,q):
 r=call(p,q);assert r.returncode==0,r.stderr;return hashlib.sha256(r.stdout).hexdigest()
def ordinary(rows):
 a=dict(required_columns=[],candidates=[dict(column='left_outcome',cost=0),dict(column='right_outcome',cost=0)],strata=[dict(stratum_id='conditional_panel',minimum_complete=0,rows=rows)])
 h=dict(frontier_request=a,frontier_stdout_sha256=digest(A,a),analyses=[dict(analysis_id='left',outcome_column='left_outcome',optional_columns=['left_outcome']),dict(analysis_id='right',outcome_column='right_outcome',optional_columns=['right_outcome'])])
 i=dict(denominator_request=h,denominator_stdout_sha256=digest(D,h),weights=[dict(stratum_id='conditional_panel',weight=1)])
 u=[dict(stratum_id='conditional_panel',row_ordinal=j,side=side,kind='absent' if label not in row else 'null') for j,row in enumerate(rows) for side,label in [('left','left_outcome'),('right','right_outcome')] if row.get(label) is None]
 q=dict(discordance_request=i,discordance_stdout_sha256=digest(I,i),unresolved_cells=u,mode='explicit_unknown_boolean_context_sensitivity')
 return q,digest(J,q)
def projection(tr,indices):
 rows=[]
 for n in sorted(range(len(tr)),key=lambda i:'synthetic-secret-'+str(i)):
  r={}
  for k,j in zip(('left_outcome','right_outcome'),indices):
   if tr[n][j] in 'OM':r[k]=tr[n][j]=='O'
  rows.append(r)
 return rows
def make(tr,indices=(0,1),nonfull=False,equalities=False):
 ids=['synthetic-secret-'+str(i) for i in range(len(tr))];waves=['w0','w1']
 records=[dict(id=i,wave=w,eligible=x!='I',observed=x=='O') for i,v in zip(ids,tr) for w,x in zip(waves,v) if x!='U']
 eq=[dict(group_id='g0',cells=[dict(id=ids[0],wave='w0'),dict(id=ids[0],wave='w1')])] if equalities else []
 c=dict(coupled_request=dict(panel=dict(baseline_roster=ids,later_waves=waves,selected_waves=waves,records=records),equality_groups=eq),targets=[dict(wave=w,mode='repeat',measure='eligible_count',op='>=' if nonfull else '==',value='0' if nonfull else str(len(tr))) for w in waves])
 g=dict(joint_request=c,joint_stdout_sha256=digest(C,c),target_indices=list(indices));h=dict(common_request=g,common_stdout_sha256=digest(G,g))
 q=dict(panel_request=h,panel_stdout_sha256=digest(H,h),compatibility={'mode':'explicit_full_eligibility_conditional_boolean_sensitivity'},sensitivity_request=None,sensitivity_stdout_sha256=None)
 if not nonfull and not equalities and not any('I' in v for v in tr):q['sensitivity_request'],q['sensitivity_stdout_sha256']=ordinary(projection(tr,indices))
 return q
def brute(tr,idx):
 u=[(i,j) for i,r in enumerate(tr) for j,x in enumerate(r) if x=='U'];hist=Counter()
 for vs in itertools.product('OM',repeat=len(u)):
  rows=[list(r) for r in tr]
  for (i,j),v in zip(u,vs):rows[i][j]=v
  pairs=[(r[idx[0]]=='O',r[idx[1]]=='O') for r in rows];hist[sum(x!=y for x,y in pairs),sum(int(y)-int(x) for x,y in pairs)]+=1
 return hist
class Test(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertNotIn(b'synthetic-secret-',r.stdout);return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def check(self,tr,idx=(0,1)):
  r=self.good(make(tr,idx));self.assertEqual(r['actual_families'],['L12','L06']);u=sum(v.count('U') for v in tr)
  self.assertEqual(r['original_ternary_completion_count'],3**u);self.assertEqual(r['conditional_boolean_completion_count'],2**u)
  got=Counter({(x['discordant_count'],x['signed_count_right_minus_left']):x['completion_count'] for x in r['conditional_support']['joint_support']});self.assertEqual(got,brute(tr,idx))
  return r
 def test_ternary_to_conditional_boolean(self):
  r=self.check(['UO']);self.assertEqual(r['original_ternary_completion_count'],3);self.assertEqual(r['conditional_boolean_completion_count'],2);self.assertEqual(r['conditional_support']['signed_difference_bounds'],['0','1'])
 def test_reverse_signed_and_empty(self):
  r=self.check(['UO'],(1,0));self.assertEqual(r['conditional_support']['signed_difference_bounds'],['-1','0']);r=self.check([]);self.assertIsNone(r['conditional_support']['discordance_rate_bounds'])
 def test_known_ineligible_or_constraints_withheld(self):
  for q in [make(['IO']),make(['UU'],nonfull=True),make(['UU'],equalities=True)]:
   r=self.good(q);self.assertEqual(r['actual_families'],['L12']);self.assertIsNone(r['conditional_support']);self.assertIsNone(r['projection_sha256'])
   q['sensitivity_request'],q['sensitivity_stdout_sha256']=ordinary([{}]);self.bad(q)
 def test_rebound_wrong_projection_declaration(self):
  q=make(['UO']);q['sensitivity_request'],q['sensitivity_stdout_sha256']=ordinary([{'left_outcome':False,'right_outcome':True}]);self.bad(q)
  q=make(['UO']);q['sensitivity_request'],q['sensitivity_stdout_sha256']=ordinary([{'left_outcome':None,'right_outcome':True}]);self.bad(q)
  q=make(['UO']);q['sensitivity_request'],q['sensitivity_stdout_sha256']=ordinary([{}, {'right_outcome':True}]);self.bad(q)
 def test_seeded_conditional_oracle(self):
  rng=random.Random(120610)
  for _ in range(6):self.check([''.join(rng.choice('OMU') for _ in range(2)) for i in range(rng.randrange(4))])
 def test_8U_boundary(self):
  r=self.check(['UU']*4);self.assertEqual(r['original_ternary_completion_count'],6561);self.assertEqual(r['conditional_boolean_completion_count'],256)
 def test_stale_and_malformed(self):
  q=make(['UO']);z=copy.deepcopy(q);z['panel_stdout_sha256']='0'*64;self.bad(z);z=copy.deepcopy(q);z['sensitivity_stdout_sha256']='0'*64;self.bad(z);self.bad(b'{"panel_request":{},"panel_request":{}}')
 def test_all_literal_dependency_gates(self):
  q=make(['UO']);deps=[C,G,H,A,D,I,J,ROOT/'portable_lattice/l12/attrition.py',ROOT/'portable_lattice/l12/roster-retention-bounds/retention_bounds.py',ROOT/'portable_lattice/l12/coupled-retention/coupled_retention.py',ROOT/'portable_lattice/l06/missingness.py']
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for p in deps:
    x=root/p.relative_to(ROOT);x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,x)
   for p in deps:
    x=root/p.relative_to(ROOT);b=x.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';x.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));x.unlink()
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));x.write_bytes(b)
if __name__=='__main__':unittest.main()
