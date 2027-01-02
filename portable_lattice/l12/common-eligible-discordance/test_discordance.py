from pathlib import Path
from fractions import Fraction
from collections import Counter
import copy,hashlib,itertools,json,random,shutil,subprocess,sys,tempfile,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'discordance.py';C=ROOT/'portable_lattice/l12/cross-horizon-joint/cross_horizon.py';G=ROOT/'portable_lattice/l12/common-eligible-denominators/common_eligible.py'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=120)
def scenario(tr,groups=(),targets=None):
 n=len(tr[0]) if tr else 2;waves=['w'+str(i) for i in range(n)];ids=['synthetic-secret-'+str(i) for i in range(len(tr))]
 records=[dict(id=i,wave=w,eligible=t!='I',observed=t=='O') for i,v in zip(ids,tr) for w,t in zip(waves,v) if t!='U']
 eq=[dict(group_id='g'+str(j),cells=[dict(id=ids[i],wave=waves[k]) for i,k in cells]) for j,cells in enumerate(groups)]
 return dict(coupled_request=dict(panel=dict(baseline_roster=ids,later_waves=waves,selected_waves=waves,records=records),equality_groups=eq),targets=targets or [dict(wave=waves[0],mode='repeat',measure='observed_count',op='>=',value='0'),dict(wave=waves[1],mode='repeat',measure='eligible_count',op='>=',value='0')])
def make(q,indices=(0,1)):
 c=call(C,q);assert c.returncode==0,c.stderr
 g=dict(joint_request=q,joint_stdout_sha256=hashlib.sha256(c.stdout).hexdigest(),target_indices=list(indices))
 r=call(G,g);assert r.returncode==0,r.stderr
 return dict(common_request=g,common_stdout_sha256=hashlib.sha256(r.stdout).hexdigest())
def sets(v,h,mode):
 obs=set();elig=set()
 for i,r in enumerate(v):
  p=r[:h+1]
  o,e=(p[-1]=='O',p[-1]!='I') if mode=='repeat' else ('O' in p,any(x!='I' for x in p)) if mode=='by_horizon' else (all(x=='O' for x in p),all(x!='I' for x in p))
  if o:obs.add(i)
  if e:elig.add(i)
 return obs,elig
def oracle(tr,groups,q,idx):
 u=[(i,j) for i,r in enumerate(tr) for j,x in enumerate(r) if x=='U'];c=Counter();waves=q['coupled_request']['panel']['selected_waves']
 for values in itertools.product('OMI',repeat=len(u)):
  v=[list(r) for r in tr]
  for (i,j),x in zip(u,values):v[i][j]=x
  if any(len({v[i][j]!='I' for i,j in g})!=1 for g in groups):continue
  os=[];es=[];flags=[]
  for t in q['targets']:
   o,e=sets(v,waves.index(t['wave']),t['mode']);os.append(o);es.append(e)
   f=Fraction(len(o)) if t['measure']=='observed_count' else Fraction(len(e)) if t['measure']=='eligible_count' else Fraction(len(o),len(e)) if e else None;z=Fraction(t['value'])
   flags.append(None if f is None else {'<':f<z,'<=':f<=z,'==':f==z,'>=':f>=z,'>':f>z}[t['op']])
  l,r=idx;common=es[l]&es[r];ct=Counter((i in os[l],i in os[r]) for i in common)
  key=(len(es[l]),len(es[r]),len(os[l]),len(os[r]),ct[True,True],ct[True,False],ct[False,True],ct[False,False],tuple(flags));c[key]+=1
 return c
class Test(unittest.TestCase):
 def good(self,q):
  p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''));self.assertNotIn(b'synthetic-secret-',p.stdout);return json.loads(p.stdout)
 def bad(self,q):
  p=call(CLI,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def check(self,tr,groups=(),targets=None,indices=(0,1)):
  q=scenario(tr,groups,targets);r=self.good(make(q,indices));expected=oracle(tr,groups,q,indices);got=Counter()
  for x in r['profiles']:
   l,z=x['analyses'];p=x['paired'];cc=p['cells']
   key=(l['own']['denominator'],z['own']['denominator'],l['own']['observed'],z['own']['observed'],cc['oo'],cc['om'],cc['mo'],cc['mm'],tuple(x['constraint_results']))
   got[key]+=x['completion_count'];n=sum(cc.values())
   self.assertEqual(p['denominator'],n);self.assertEqual(p['discordance_rate'],str(Fraction(cc['om']+cc['mo'],n)) if n else None)
  self.assertEqual(got,expected);return r
 def test_same_marginals_distinct_discordance(self):
  a=self.check(['OM','MO']);b=self.check(['OO','MM'])
  self.assertEqual(a['profiles'][0]['paired']['discordance_rate'],'1');self.assertEqual(b['profiles'][0]['paired']['discordance_rate'],'0')
  self.assertEqual(a['profiles'][0]['common_rate_difference_right_minus_left'],b['profiles'][0]['common_rate_difference_right_minus_left'])
 def test_empty_common_and_undefined_original(self):
  t=[dict(wave='w0',mode='repeat',measure='eligible_ratio',op='>=',value='0'),dict(wave='w1',mode='repeat',measure='eligible_ratio',op='>=',value='0')]
  a=self.check(['OI','IO'],targets=t);self.assertIsNone(a['profiles'][0]['paired']['discordance_rate']);self.assertEqual(a['support']['all_admissible']['undefined_common_count'],1)
  b=self.check([],targets=t);self.assertEqual(b['undefined_completion_count'],1);self.assertEqual(b['support']['original_conjunction_satisfying']['completion_count'],0)
 def test_coupling_and_condition(self):
  t=[dict(wave='w0',mode='repeat',measure='observed_count',op='==',value='1'),dict(wave='w1',mode='repeat',measure='eligible_ratio',op='==',value='0')]
  r=self.check(['UU'],[[(0,0),(0,1)]],targets=t)
  self.assertEqual(r['coupled_completion_count'],5);self.assertEqual(r['support']['original_conjunction_satisfying']['completion_count'],1);self.assertEqual(r['support']['original_conjunction_satisfying']['rate_min'],'1')
 def test_seeded_oracle(self):
  rng=random.Random(1208)
  t=[dict(wave='w1',mode='by_horizon',measure='eligible_ratio',op='>=',value='1/2'),dict(wave='w2',mode='continuous',measure='eligible_count',op='>=',value='1')]
  for _ in range(10):self.check([''.join(rng.choice('OMIU') for _ in range(3)) for j in range(2)],targets=t,indices=(1,0))
 def test_full_6561(self):
  r=self.check(['UU']*4);self.assertEqual(r['coupled_completion_count'],6561);self.assertEqual(sum(x['completion_count'] for x in r['profiles']),6561)
 def test_stale_receipt_malformed(self):
  q=make(scenario(['OO']))
  bad=copy.deepcopy(q);bad['common_stdout_sha256']='0'*64;self.bad(bad)
  bad=copy.deepcopy(q);bad['common_request']['target_indices']=[1,0];self.bad(bad)
  self.bad(b'{"common_request":{},"common_request":{}}');self.bad(b' '*526337)
 def test_all_literal_dependency_gates(self):
  q=make(scenario(['OO']));deps=['attrition.py','roster-retention-bounds/retention_bounds.py','coupled-retention/coupled_retention.py','cross-horizon-joint/cross_horizon.py','common-eligible-denominators/common_eligible.py']
  with tempfile.TemporaryDirectory() as td:
   dst=Path(td)/'portable_lattice/l12';dst.mkdir(parents=True);local=dst/'common-eligible-discordance/discordance.py';local.parent.mkdir();shutil.copyfile(CLI,local)
   for dep in deps:
    x=dst/dep;x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/'portable_lattice/l12'/dep,x)
   for dep in deps:
    x=dst/dep;b=x.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';x.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(local,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));x.unlink()
    r=call(local,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));x.write_bytes(b)
if __name__=='__main__':unittest.main()
