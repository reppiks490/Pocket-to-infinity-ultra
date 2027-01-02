from pathlib import Path
from fractions import Fraction
from collections import Counter
import copy,hashlib,itertools,json,random,shutil,subprocess,sys,tempfile,unittest
P=Path(__file__).resolve().parent;C=P.parent/'cross-horizon-joint'/'cross_horizon.py';J=P/'three_common.py'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def call(path,q,ok=True):
 p=subprocess.run([sys.executable,'-I','-B',str(path)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=90)
 if ok:assert p.returncode==0,p.stderr;return json.loads(p.stdout),p.stdout
 assert p.returncode==2 and not p.stdout,(p.returncode,p.stderr)
def scenario(tr,groups=(),targets=None):
 n=len(tr[0]) if tr else 3;waves=['w'+str(i) for i in range(n)];ids=['synthetic-'+str(i) for i in range(len(tr))]
 records=[dict(id=i,wave=w,eligible=t!='I',observed=t=='O') for i,v in zip(ids,tr) for w,t in zip(waves,v) if t!='U']
 eq=[dict(group_id='g'+str(j),cells=[dict(id=ids[i],wave=waves[k]) for i,k in cells]) for j,cells in enumerate(groups)]
 return dict(coupled_request=dict(panel=dict(baseline_roster=ids,later_waves=waves,selected_waves=waves,records=records),equality_groups=eq),targets=targets or [dict(wave=waves[i],mode='repeat',measure='eligible_count',op='>=',value='0') for i in range(3)])
def make(q,ix=(0,1,2)):
 _,o=call(C,q);return dict(joint_request=q,joint_stdout_sha256=hashlib.sha256(o).hexdigest(),target_indices=list(ix))
def oracle(tr,groups,q,y):
 u=[(i,j) for i,r in enumerate(tr) for j,x in enumerate(r) if x=='U'];allp=Counter();truep=Counter();w=q['joint_request']['coupled_request']['panel']['selected_waves'];targets=q['joint_request']['targets'];js=[w.index(targets[i]['wave']) for i in q['target_indices']]
 for values in itertools.product('OMI',repeat=len(u)):
  v=[list(r) for r in tr]
  for (i,j),x in zip(u,values):v[i][j]=x
  if any(len({v[i][j]!='I' for i,j in g})!=1 for g in groups):continue
  flags=[]
  for t in targets:
   j=w.index(t['wave']);o=e=0
   for r in v:
    p=r[:j+1];a,b=(p[-1]=='O',p[-1]!='I') if t['mode']=='repeat' else ('O' in p,any(x!='I' for x in p)) if t['mode']=='by_horizon' else (all(x=='O' for x in p),all(x!='I' for x in p))
    o+=a;e+=b
   a=Fraction(o) if t['measure']=='observed_count' else Fraction(e) if t['measure']=='eligible_count' else Fraction(o,e) if e else None;b=Fraction(t['value']);flags.append(None if a is None else {'<':a<b,'<=':a<=b,'==':a==b,'>=':a>=b,'>':a>b}[t['op']])
  masks=Counter(sum(1<<i for i,j in enumerate(js) if r[j]!='I') for r in v)
  common=[r for r in v if all(r[j]!='I' for j in js)];obs=[sum(r[j]=='O' for r in common) for j in js];joint=sum(all(r[j]=='O' for j in js) for r in common)
  key=(tuple(masks[i] for i in range(8)),tuple(obs),joint)
  allp[key]+=1
  if all(x is True for x in flags):truep[key]+=1
 def check(want,got):
  actual={ (tuple(x['eligible_mask_counts']),tuple(x['common_observed_counts']),x['all_three_observed_count']):x['completion_count'] for x in got['profiles']}
  assert actual==want
  assert got['completion_count']==sum(want.values())
  assert got['common_undefined_completion_count']==sum(n for k,n in want.items() if not k[0][7])
  for i,j in enumerate(got['common_rate_support']):
   vals=[Fraction(k[1][i],k[0][7]) for k in want if k[0][7]]
   assert j['minimum']==(str(min(vals)) if vals else None) and j['maximum']==(str(max(vals)) if vals else None)
 check(allp,y['all_admissible']);check(truep,y['original_conjunction_true'])
class Tests(unittest.TestCase):
 def check(self,tr,groups=(),targets=None,ix=(0,1,2)):
  q=make(scenario(tr,groups,targets),ix);y,o=call(J,q);oracle(tr,groups,q,y);self.assertNotIn(b'synthetic-',o);return y
 def test_pairwise_not_triple(self):
  a=self.check(['III','IOO','OIO','OOI']);b=self.check(['OOO','OII','IOI','IIO'])
  x=a['all_admissible']['profiles'][0];z=b['all_admissible']['profiles'][0]
  self.assertEqual(x['pairwise_eligible_counts'],z['pairwise_eligible_counts']);self.assertEqual((x['common_eligible_count'],z['common_eligible_count']),(0,1))
 def test_known_common_observed(self):
  a=self.check(['OMO','MOO','III'])
  x=a['all_admissible']['profiles'][0];self.assertEqual(x['common_observed_counts'],[1,1,2]);self.assertEqual(x['all_three_observed_count'],0)
 def test_seeded(self):
  rng=random.Random(1203)
  for _ in range(16):
   tr=[''.join(rng.choice('OMIU') for _ in range(3)) for i in range(2)]
   self.check(tr)
 def test_equality_and_conditioned(self):
  t=[dict(wave='w0',mode='repeat',measure='eligible_ratio',op='>=',value='0'),dict(wave='w1',mode='repeat',measure='observed_count',op='==',value='1'),dict(wave='w2',mode='repeat',measure='eligible_count',op='>=',value='0')]
  self.check(['UUU'],[[(0,0),(0,2)]],t)
 def test_empty_and_max(self):
  self.check([]);a=self.check(['UUU','UUU','UUI']);self.assertEqual(a['coupled_completion_count'],6561)
 def test_four_targets_three_nominated(self):
  t=[dict(wave="w"+str(i),mode="repeat" if i!=1 else "by_horizon",measure="eligible_count",op=">=",value="0") for i in range(4)]
  y=self.check(["OUIO","MIOO"],targets=t,ix=(0,2,3));self.assertEqual(y["nominated_unknown_cell_count"],0);self.assertEqual(y["unknown_cell_count"],1)
 def test_refusals(self):
  q=make(scenario(['OOO']))
  for f in [lambda x:x.update(joint_stdout_sha256='0'*64),lambda x:x.update(target_indices=[0,0,2]),lambda x:x.update(target_indices=[True,1,2]),lambda x:x.update(target_indices=[2,1,0]),lambda x:x.update(extra=True)]:
   z=copy.deepcopy(q);f(z);call(J,z,False)
  t=copy.deepcopy(q['joint_request']);t['targets'][2]['mode']='continuous';call(J,make(t),False)
  raw=canon(q);n=524288+1024;self.assertEqual(call(J,raw+b' '*(n-len(raw)))[0],call(J,q)[0])
  for v in [raw+b' '*(n+1-len(raw)),b'{"x":1,"x":2}',b'\xff']:call(J,v,False)
 def test_dependency(self):
  q=make(scenario(['OOO']));expected,_=call(J,q)
  with tempfile.TemporaryDirectory() as td:
   d=Path(td)/'portable_lattice'/'l12';shutil.copytree(P.parent,d);p=d/'common-eligible-denominators/common_eligible.py';b=p.read_bytes();mark=Path(td)/'marker';p.write_bytes(("open("+repr(str(mark))+").close()\n").encode()+b)
   r=subprocess.run([sys.executable,'-I','-B',str(d/P.name/J.name)],input=canon(q),capture_output=True,timeout=90);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(mark.exists());p.write_bytes(b);self.assertEqual(call(d/P.name/J.name,q)[0],expected)
if __name__=='__main__':unittest.main()
