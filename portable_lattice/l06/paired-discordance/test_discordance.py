from pathlib import Path
from fractions import Fraction
from collections import Counter
import copy,hashlib,json,os,random,shutil,subprocess,sys,tempfile,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'discordance.py'
A=ROOT/'portable_lattice/l06/observed-frontier/observed_frontier.py'
H=ROOT/'portable_lattice/l06/paired-outcome-denominators/denominators.py'
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode()
def call(p,v):
 return subprocess.run([sys.executable,'-I','-B',str(p)],input=v if isinstance(v,bytes) else canon(v),capture_output=True,timeout=60)
def sample(groups):
 return dict(required_columns=['left_y','right_y'],candidates=[dict(column='a',cost=1),dict(column='b',cost=0)],strata=[dict(stratum_id=k,minimum_complete=0,rows=v) for k,v in groups])
def row(x,y):return dict(left_y=x,right_y=y,a=0,b=False)
def make(groups,weights=None):
 a=sample(groups);p=call(A,a);assert p.returncode==0,p.stderr
 h=dict(frontier_request=a,frontier_stdout_sha256=hashlib.sha256(p.stdout).hexdigest(),analyses=[dict(analysis_id='L',outcome_column='left_y',optional_columns=['a']),dict(analysis_id='R',outcome_column='right_y',optional_columns=['b'])])
 p=call(H,h);assert p.returncode==0,p.stderr
 return dict(denominator_request=h,denominator_stdout_sha256=hashlib.sha256(p.stdout).hexdigest(),weights=[dict(stratum_id=k,weight=w) for k,w in (weights if weights is not None else [(k,1) for k,v in groups])])
class Test(unittest.TestCase):
 def good(self,q):
  p=call(CLI,q);self.assertEqual(p.returncode,0,p.stderr.decode());self.assertEqual(p.stderr,b'');return json.loads(p.stdout)
 def bad(self,q):
  p=call(CLI,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_same_marginals_opposite_agreement(self):
  r=self.good(make([('s',[row(True,True),row(False,False)])]))['strata'][0]
  s=self.good(make([('s',[row(True,False),row(False,True)])]))['strata'][0]
  self.assertEqual((r['paired']['discordance_rate'],s['paired']['discordance_rate']),('0','1'))
  self.assertEqual(r['paired']['signed_difference'],'0');self.assertEqual(s['paired']['signed_difference'],'0')
 def test_empty_positive_withholds_not_renormalized(self):
  q=make([('a',[row(True,False)]),('b',[])],[('a',1),('b',1)])
  r=self.good(q);self.assertIsNone(r['reference']['cell_rates']);self.assertEqual(r['reference']['unavailable_positive_weight_strata'],['b'])
  self.assertEqual(r['pooled']['signed_difference'],'-1')
  q['weights'][1]['weight']=0;r=self.good(q);self.assertEqual(r['reference']['signed_difference'],'-1')
 def test_weighted_vs_pooled(self):
  r=self.good(make([('a',[row(True,False)]),('b',[row(False,True)]*3)],[('a',3),('b',1)]))
  self.assertEqual(r['pooled']['signed_difference'],'1/2');self.assertEqual(r['reference']['signed_difference'],'-1/2')
 def test_missing_null_false_and_exclusive(self):
  rows=[row(False,False),{'left_y':True,'right_y':False,'a':0},{'left_y':False,'right_y':True,'b':''},{'a':0,'b':0,'left_y':None,'right_y':False},{'a':0,'b':0,'right_y':False}]
  s=self.good(make([('s',rows)]))['strata'][0]
  self.assertEqual(s['paired']['cells'],dict(tt=0,tf=0,ft=0,ff=1));self.assertEqual(s['membership'],dict(both=1,left_only=1,right_only=1,neither=2))
  self.assertEqual(s['outcome_states'][0],dict(absent=1,null=1,observed=3))
 def test_random_independent_pair_oracle(self):
  rng=random.Random(706)
  for _ in range(12):
   rows=[]
   for i in range(rng.randrange(9)):
    d={k:rng.choice([True,False,None]) for k in ('left_y','right_y') if rng.randrange(4)}
    d.update({k:rng.choice([0,False,'',None]) for k in ('a','b') if rng.randrange(4)})
    rows.append(d)
   r=self.good(make([('s',rows)]))['strata'][0]['paired'];pairs=[(d['left_y'],d['right_y']) for d in rows if all(k in d and d[k] is not None for k in ('left_y','right_y','a','b'))]
   c=Counter(pairs);self.assertEqual(r['cells'],{k:c[v] for k,v in zip(('tt','tf','ft','ff'),((True,True),(True,False),(False,True),(False,False)))})
   self.assertEqual(r['discordance_rate'],str(Fraction(sum(x!=y for x,y in pairs),len(pairs))) if pairs else None)
 def test_bad_weights_and_stale_receipt(self):
  q=make([('s',[row(True,False)])])
  for w in ([],[dict(stratum_id='s',weight=True)],[dict(stratum_id='s',weight=0)],[dict(stratum_id='s',weight=1000001)],[dict(stratum_id='z',weight=1)],[dict(stratum_id='s',weight=1)]*2):
   u=copy.deepcopy(q);u['weights']=w;self.bad(u)
  u=copy.deepcopy(q);u['denominator_stdout_sha256']='0'*64;self.bad(u)
  self.bad(b'{"weights":[],"weights":[]}');self.bad(b' '*524289)
 def test_actual_row_cap(self):
  q=make([('s',[row(False,True)]*256)]);self.assertEqual(self.good(q)['pooled']['denominator'],256)
 def test_literal_dependency_gate(self):
  q=make([('s',[row(True,True)])])
  with tempfile.TemporaryDirectory() as td:
   dst=Path(td)/'portable_lattice/l06';dst.mkdir(parents=True)
   deps=['missingness.py','observed-frontier/observed_frontier.py','paired-outcome-denominators/denominators.py']
   local=dst/'paired-discordance/discordance.py';local.parent.mkdir();shutil.copyfile(CLI,local)
   for dep in deps:
    p=dst/dep;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/'portable_lattice/l06'/dep,p)
   for dep in deps:
    p=dst/dep;b=p.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';p.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(local,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
    p.unlink();r=call(local,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));p.write_bytes(b)
if __name__=='__main__':unittest.main()
