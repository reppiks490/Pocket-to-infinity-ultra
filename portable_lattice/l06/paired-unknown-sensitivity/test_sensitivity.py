from pathlib import Path
from fractions import Fraction
from collections import Counter
import copy,hashlib,itertools,json,random,shutil,subprocess,sys,tempfile,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'sensitivity.py';A=ROOT/'portable_lattice/l06/observed-frontier/observed_frontier.py';H=ROOT/'portable_lattice/l06/paired-outcome-denominators/denominators.py';I=ROOT/'portable_lattice/l06/paired-discordance/discordance.py'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=90)
def digest(p,q):
 r=call(p,q);assert r.returncode==0,r.stderr;return hashlib.sha256(r.stdout).hexdigest()
def row(l,r):
 x=dict(a=0,b=False)
 if l!='absent':x['l']=l
 if r!='absent':x['r']=r
 return x
def make(groups):
 a=dict(required_columns=[],candidates=[dict(column=k,cost=0) for k in ('a','b','l','r')],strata=[dict(stratum_id=s,minimum_complete=0,rows=rows) for s,rows in groups])
 h=dict(frontier_request=a,frontier_stdout_sha256=digest(A,a),analyses=[dict(analysis_id='left',outcome_column='l',optional_columns=['a','l']),dict(analysis_id='right',outcome_column='r',optional_columns=['b','r'])])
 i=dict(denominator_request=h,denominator_stdout_sha256=digest(H,h),weights=[dict(stratum_id=s,weight=1) for s,_ in groups])
 u=[]
 for s,rows in groups:
  for j,x in enumerate(rows):
   if all(k in x and x[k] is not None for k in ('a','b')):
    for side,k in [('left','l'),('right','r')]:
     if k not in x or x[k] is None:u.append(dict(stratum_id=s,row_ordinal=j,side=side,kind='absent' if k not in x else 'null'))
 return dict(discordance_request=i,discordance_stdout_sha256=digest(I,i),unresolved_cells=u,mode='explicit_unknown_boolean_context_sensitivity')
def brute(groups):
 rows=[x for s,rs in groups for x in rs if all(k in x and x[k] is not None for k in ('a','b'))]
 u=[(j,k) for j,x in enumerate(rows) for k in ('l','r') if x.get(k) is None];hist=Counter()
 for bits in itertools.product((False,True),repeat=len(u)):
  v=[x.copy() for x in rows]
  for (j,k),bit in zip(u,bits):v[j][k]=bit
  hist[sum(x['l']!=x['r'] for x in v),sum(int(x['r'])-int(x['l']) for x in v)]+=1
 return len(rows),hist
class Test(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''));return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def check(self,g):
  r=self.good(make(g));n,h=brute(g);po=r['pooled_scenario'];self.assertEqual(po['denominator'],n)
  self.assertEqual(Counter({(x['discordant_count'],x['signed_count_right_minus_left']):x['completion_count'] for x in po['joint_support']}),h)
  for group,out in zip(sorted(g),r['strata']):
   d,z=brute([group]);self.assertEqual(out['scenario']['denominator'],d)
   self.assertEqual(Counter({(x['discordant_count'],x['signed_count_right_minus_left']):x['completion_count'] for x in out['scenario']['joint_support']}),z)
  return r
 def test_same_observed_opposite_signed_support(self):
  a=self.check([('s',[row(True,True),row('absent',True)])]);b=self.check([('s',[row(True,True),row('absent',False)])])
  self.assertEqual(a['strata'][0]['observed_common'],b['strata'][0]['observed_common'])
  self.assertEqual(a['pooled_scenario']['signed_difference_bounds'],['0','1/2']);self.assertEqual(b['pooled_scenario']['signed_difference_bounds'],['-1/2','0'])
 def test_joint_not_cartesian(self):
  r=self.check([('s',[row('absent',True)])])['pooled_scenario'];self.assertEqual(len(r['joint_support']),2)
  self.assertEqual({(x['discordant_count'],x['signed_count_right_minus_left']) for x in r['joint_support']},{(0,0),(1,1)})
 def test_context_excluded_absent_null_false(self):
  g=[('s',[row(False,False),row(None,'absent'),{'a':0,'l':True}])]
  r=self.check(g)['strata'][0];self.assertEqual(r['context_excluded_rows'],1);self.assertEqual(r['unresolved_kind_counts'],dict(absent=1,null=1));self.assertEqual(r['scenario']['completion_count'],4)
 def test_empty_and_cross_strata(self):
  r=self.check([('a',[]),('b',[row('absent',None)])]);self.assertIsNone(r['strata'][0]['scenario']['discordance_rate_bounds']);self.assertEqual(r['pooled_scenario']['completion_count'],4)
 def test_seeded_brute(self):
  rng=random.Random(610)
  for _ in range(10):
   self.check([('a',[row(rng.choice([True,False,None,'absent']),rng.choice([True,False,None,'absent'])) for i in range(rng.randrange(4))]),('b',[row(False,True)])])
 def test_bad_declarations_and_stale_hash(self):
  q=make([('s',[row('absent',False)])]);u=q['unresolved_cells'][0]
  for bad in ([],[u,u],[dict(u,kind='null')],[dict(u,row_ordinal=1)],[dict(u,side='right')],[dict(u,row_ordinal=True)]):
   v=copy.deepcopy(q);v['unresolved_cells']=bad;self.bad(v)
  v=copy.deepcopy(q);v['discordance_stdout_sha256']='0'*64;self.bad(v);self.bad(b'{"mode":"x","mode":"x"}')
 def test_4096_cap(self):
  g=[('s',[row(None,'absent')]*6)];self.assertEqual(self.check(g)['pooled_scenario']['completion_count'],4096)
  self.bad(make([('s',[row(None,'absent')]*7)]))
 def test_all_literal_gates(self):
  q=make([('s',[row(False,True)])]);deps=[A,H,I,ROOT/'portable_lattice/l06/missingness.py']
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for p in deps:
    x=root/p.relative_to(ROOT);x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,x)
   for p in deps:
    x=root/p.relative_to(ROOT);b=x.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';x.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));x.unlink()
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));x.write_bytes(b)
if __name__=='__main__':unittest.main()
