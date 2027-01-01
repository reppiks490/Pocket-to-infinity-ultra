from pathlib import Path
from fractions import Fraction
from collections import Counter
import copy,hashlib,itertools,json,random,shutil,subprocess,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;CLI=HERE/'common_eligible.py';C=ROOT/'portable_lattice/l12/cross-horizon-joint/cross_horizon.py'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=90)
def scenario(trajectories,groups=(),targets=None):
 n=len(trajectories[0]) if trajectories else 2;waves=['w'+str(i) for i in range(n)];ids=['secret-'+str(i) for i in range(len(trajectories))]
 records=[dict(id=i,wave=w,eligible=t!='I',observed=t=='O') for i,v in zip(ids,trajectories) for w,t in zip(waves,v) if t!='U']
 eq=[dict(group_id='g'+str(j),cells=[dict(id=ids[i],wave=waves[k]) for i,k in cells]) for j,cells in enumerate(groups)]
 return dict(coupled_request=dict(panel=dict(baseline_roster=ids,later_waves=waves,selected_waves=waves,records=records),equality_groups=eq),targets=targets or [dict(wave=waves[0],mode='repeat',measure='observed_count',op='>=',value='0'),dict(wave=waves[1],mode='repeat',measure='eligible_count',op='>=',value='0')])
def make(q,indices=(0,1)):
 p=call(C,q);assert p.returncode==0,p.stderr
 return dict(joint_request=q,joint_stdout_sha256=hashlib.sha256(p.stdout).hexdigest(),target_indices=list(indices))
def sets(v,h,mode):
 obs=set();elig=set()
 for i,r in enumerate(v):
  p=r[:h+1]
  o,e=(p[-1]=='O',p[-1]!='I') if mode=='repeat' else ('O' in p,any(x!='I' for x in p)) if mode=='by_horizon' else (all(x=='O' for x in p),all(x!='I' for x in p))
  if o:obs.add(i)
  if e:elig.add(i)
 return obs,elig
def oracle(tr,groups,q,indices):
 u=[(i,j) for i,r in enumerate(tr) for j,x in enumerate(r) if x=='U'];c=Counter()
 waves=q['coupled_request']['panel']['selected_waves']
 for values in itertools.product('OMI',repeat=len(u)):
  v=[list(r) for r in tr]
  for (i,j),x in zip(u,values):v[i][j]=x
  if any(len({v[i][j]!='I' for i,j in g})!=1 for g in groups):continue
  os=[];es=[];flags=[]
  for t in q['targets']:
   o,e=sets(v,waves.index(t['wave']),t['mode']);os.append(o);es.append(e)
   f=Fraction(len(o)) if t['measure']=='observed_count' else Fraction(len(e)) if t['measure']=='eligible_count' else Fraction(len(o),len(e)) if e else None
   a=Fraction(t['value']);flags.append(None if f is None else {'<':f<a,'<=':f<=a,'==':f==a,'>=':f>=a,'>':f>a}[t['op']])
  l,r=indices;common=es[l]&es[r]
  key=(len(es[l]),len(es[r]),len(common),len(os[l]),len(os[r]),len(os[l]&common),len(os[r]&common),tuple(flags))
  c[key]+=1
 return c
class Test(unittest.TestCase):
 def check(self,tr,groups=(),targets=None,indices=(0,1)):
  q=scenario(tr,groups,targets);p=call(CLI,make(q,indices));self.assertEqual((p.returncode,p.stderr),(0,b''));r=json.loads(p.stdout);want=oracle(tr,groups,q,indices)
  actual=Counter()
  for x in r['profiles']:
   l,z=x['analyses'];key=(l['own']['denominator'],z['own']['denominator'],x['common_eligible'],l['own']['observed'],z['own']['observed'],l['common']['observed'],z['common']['observed'],tuple(x['constraint_results']))
   actual[key]+=x['completion_count']
   self.assertEqual(l['own']['observed'],l['common']['observed']+l['exclusive']['observed']);self.assertEqual(z['own']['observed'],z['common']['observed']+z['exclusive']['observed'])
   own=None if not key[0] or not key[1] else str(Fraction(key[4],key[1])-Fraction(key[3],key[0]))
   common=None if not key[2] else str(Fraction(key[6]-key[5],key[2]))
   self.assertEqual(x['own_rate_difference_right_minus_left'],own);self.assertEqual(x['common_rate_difference_right_minus_left'],common)
  self.assertEqual(actual,want);self.assertNotIn(b'secret-',p.stdout);return r
 def test_equal_marginal_different_common(self):
  a=self.check(['OI','IO']);b=self.check(['OO','II']);self.assertEqual(a['profiles'][0]['common_eligible'],0);self.assertEqual(b['profiles'][0]['common_eligible'],1)
  self.assertIsNone(a['profiles'][0]['common_rate_difference_right_minus_left']);self.assertEqual(b['profiles'][0]['common_rate_difference_right_minus_left'],'0')
 def test_coupled_and_undefined(self):
  self.check(['UU'],[[(0,0),(0,1)]],[dict(wave='w0',mode='repeat',measure='eligible_ratio',op='>=',value='0'),dict(wave='w1',mode='continuous',measure='eligible_ratio',op='>=',value='0')])
 def test_seeded_oracle(self):
  rng=random.Random(77)
  for _ in range(12):
   tr=[''.join(rng.choice('OMIU') for _ in range(3)) for i in range(2)]
   self.check(tr,targets=[dict(wave='w1',mode='by_horizon',measure='eligible_ratio',op='>=',value='1/2'),dict(wave='w2',mode='continuous',measure='eligible_count',op='>=',value='1')])
 def test_refusal(self):
  q=make(scenario(['OI','IO']))
  for indices in ([0,0],[0,2],[True,1],[],[0,1,2]):
   v=copy.deepcopy(q);v['target_indices']=indices;self.assertEqual(call(CLI,v).returncode,2)
  q['joint_stdout_sha256']='0'*64;self.assertEqual(call(CLI,q).returncode,2)
 def test_eight_unknown_bound(self):
  r=self.check(['UU']*4);self.assertEqual(r['coupled_completion_count'],6561);self.assertEqual(sum(x['completion_count'] for x in r['profiles']),6561)
 def test_empty_and_reverse_modes(self):
  self.check([])
  targets=[dict(wave='w0',mode='repeat',measure='observed_count',op='>=',value='0'),dict(wave='w1',mode='by_horizon',measure='eligible_ratio',op='>=',value='0'),dict(wave='w1',mode='continuous',measure='eligible_count',op='>=',value='0')]
  self.check(['OU','MI','UU'],[[(0,1),(2,0)]],targets,(2,0))
 def test_wire_exact_bound(self):
  q=make(scenario(['OO','II']));raw=canon(q);n=524288+1024
  self.assertEqual(call(CLI,raw+b' '*(n-len(raw))).returncode,0)
  for bad in (raw+b' '*(n+1-len(raw)),b'{"target_indices":[0,1],"target_indices":[0,1]}',b'{"target_indices":[0.0,1]}',b'\xff'):
   p=call(CLI,bad);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_preactivation_gate(self):
  q=make(scenario(['OI','IO']));deps=['attrition.py','roster-retention-bounds/retention_bounds.py','coupled-retention/coupled_retention.py','cross-horizon-joint/cross_horizon.py']
  with tempfile.TemporaryDirectory() as td:
   dst=Path(td)/'portable_lattice/l12';dst.mkdir(parents=True);local=dst/'common-eligible-denominators/common_eligible.py';local.parent.mkdir();shutil.copyfile(CLI,local)
   for dep in deps:
    x=dst/dep;x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/'portable_lattice/l12'/dep,x)
   for dep in deps:
    x=dst/dep;b=x.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';x.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(local,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
    x.unlink();r=call(local,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));x.write_bytes(b)
if __name__=='__main__':unittest.main(verbosity=2)
