from pathlib import Path
from fractions import Fraction
import copy,hashlib,json,random,shutil,subprocess,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;CLI=HERE/'denominators.py';A=ROOT/'portable_lattice/l06/observed-frontier/observed_frontier.py'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def call(path,q):return subprocess.run([sys.executable,'-I','-B',str(path)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=60)
def sample(rows=None):
 if rows is None:rows=[{'left_y':True,'right_y':False,'a':0,'b':False},{'left_y':False,'right_y':False,'a':''},{'left_y':False,'right_y':True,'b':1}]
 return dict(required_columns=['left_y','right_y'],candidates=[dict(column='a',cost=1),dict(column='b',cost=0)],strata=[dict(stratum_id='s',minimum_complete=0,rows=rows)])
def make(a):
 p=call(A,a);assert p.returncode==0,p.stderr
 return dict(frontier_request=a,frontier_stdout_sha256=hashlib.sha256(p.stdout).hexdigest(),analyses=[dict(analysis_id='left',outcome_column='left_y',optional_columns=['a']),dict(analysis_id='right',outcome_column='right_y',optional_columns=['b'])])
def rat(n,d):
 if not d:return None
 x=Fraction(n,d);return str(x)
class Test(unittest.TestCase):
 def check(self,a):
  q=make(a);p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''));r=json.loads(p.stdout)
  for group,out in zip(sorted(a['strata'],key=lambda x:x['stratum_id']),r['strata']):
   rows=group['rows'];sets=[]
   for spec in q['analyses']:
    keys=set(a['required_columns']+spec['optional_columns']);sets.append({i for i,x in enumerate(rows) if keys<=x.keys() and all(x[k] is not None for k in keys)})
   x,y=sets;common=x&y
   self.assertEqual(out['membership'],dict(both=len(common),left_only=len(x-y),right_only=len(y-x),neither=len(rows)-len(x|y)))
   own=[];shared=[]
   for spec,ids,got in zip(q['analyses'],sets,out['analyses']):
    n=sum(rows[i][spec['outcome_column']] is True for i in ids);c=sum(rows[i][spec['outcome_column']] is True for i in common)
    self.assertEqual(got['own'],dict(denominator=len(ids),true=n,false=len(ids)-n,rate=rat(n,len(ids))))
    self.assertEqual(got['common'],dict(denominator=len(common),true=c,false=len(common)-c,rate=rat(c,len(common))))
    own.append(Fraction(n,len(ids)) if ids else None);shared.append(Fraction(c,len(common)) if common else None)
   self.assertEqual(out['own_rate_difference_right_minus_left'],None if None in own else str(own[1]-own[0]))
   self.assertEqual(out['common_rate_difference_right_minus_left'],None if None in shared else str(shared[1]-shared[0]))
  return r
 def test_equal_own_rates_joint_difference(self):
  r=self.check(sample())['strata'][0];self.assertEqual(r['own_rate_difference_right_minus_left'],'0');self.assertEqual(r['common_rate_difference_right_minus_left'],'-1')
 def test_disjoint_and_empty_strata(self):
  a=sample([{'left_y':True,'right_y':False,'a':1},{'left_y':False,'right_y':False,'b':1}]);a['strata'].append(dict(stratum_id='empty',minimum_complete=1,rows=[]))
  r=self.check(a)['strata'][1];self.assertEqual(r['own_rate_difference_right_minus_left'],'-1');self.assertIsNone(r['common_rate_difference_right_minus_left'])
 def test_seeded_independent_oracle(self):
  rng=random.Random(913)
  for _ in range(20):
   rows=[]
   for i in range(rng.randrange(8)):
    row={}
    for k in ('left_y','right_y'):
     if rng.randrange(4):row[k]=rng.choice([True,False,None])
    for k in ('a','b'):
     if rng.randrange(4):row[k]=rng.choice([None,0,False,''])
    rows.append(row)
   self.check(sample(rows))
 def test_nonbool_even_excluded(self):
  q=make(sample([{'left_y':1,'right_y':True}]))
  p=call(CLI,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_refusals(self):
  q=make(sample())
  for key,val in [('frontier_stdout_sha256','0'*64),('extra',0)]:
   z=copy.deepcopy(q);z[key]=val;self.assertEqual(call(CLI,z).returncode,2)
  z=copy.deepcopy(q);z['analyses'][0]['outcome_column']='unknown';self.assertEqual(call(CLI,z).returncode,2)
  z=copy.deepcopy(q);z['analyses'][1]['analysis_id']='left';self.assertEqual(call(CLI,z).returncode,2)
 def test_outcomes_as_candidates_and_reversal(self):
  a=sample([{'left_y':True,'right_y':False,'a':1,'b':1}]+[{'left_y':False,'a':1}]*2+[{'right_y':True,'b':1}]*2)
  a['required_columns']=[];a['candidates'] += [dict(column='left_y',cost=0),dict(column='right_y',cost=0)]
  q=make(a)
  for spec in q['analyses']:spec['optional_columns'].append(spec['outcome_column'])
  p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''));r=json.loads(p.stdout)['strata'][0]
  self.assertEqual(r['own_rate_difference_right_minus_left'],'1/3');self.assertEqual(r['common_rate_difference_right_minus_left'],'-1');self.assertEqual(r['direction_comparison'],'opposite_direction')
 def test_actual_cap_and_wire(self):
  a=sample([{'left_y':True,'right_y':False,'a':0,'b':''}]*256);q=make(a);p=call(CLI,q);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout)['strata'][0]['membership']['both'],256)
  a['strata'][0]['rows'].append({'left_y':False,'right_y':False});self.assertEqual(call(CLI,make(a)).returncode,2)
  q=make(sample());raw=canon(q);n=512*1024
  self.assertEqual(call(CLI,raw+b' '*(n-len(raw))).returncode,0)
  self.assertEqual(call(CLI,raw+b' '*(n+1-len(raw))).returncode,2)
  for raw in (b'{"analyses":[],"analyses":[]}',b'{"x":NaN}',b'\xff'):self.assertEqual(call(CLI,raw).returncode,2)
 def test_preactivation_gate(self):
  q=make(sample());deps=['missingness.py','observed-frontier/observed_frontier.py']
  with tempfile.TemporaryDirectory() as td:
   dst=Path(td)/'portable_lattice/l06';dst.mkdir(parents=True);local=dst/'paired-outcome-denominators/denominators.py';local.parent.mkdir();shutil.copyfile(CLI,local)
   for dep in deps:
    x=dst/dep;x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/'portable_lattice/l06'/dep,x)
   for dep in deps:
    x=dst/dep;b=x.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';x.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(local,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
    x.unlink();r=call(local,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));x.write_bytes(b)
if __name__=='__main__':unittest.main(verbosity=2)
