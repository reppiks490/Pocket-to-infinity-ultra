import copy,itertools,json,pathlib,random,sys,subprocess,tempfile,shutil,unittest,importlib.util,hashlib
from fractions import Fraction
from collections import Counter
P=pathlib.Path(__file__).resolve().parent;H=P.parent/'named-pair-support'/'named.py';I=P/'coexistence.py'
s=importlib.util.spec_from_file_location('exact_test_H',H);M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
def make(old,new,pairs,k=2):
 req={}
 for side,rows in [('old',old),('new',new)]:
  claims=[];groups=[]
  for i,(g,lo,hi) in enumerate(rows):
   sid=f's{i}';claims.append(dict(source_id=sid,revision_id=side,measurement_id='m',unit='u',window_start='2026-01-01T00:00:00Z',window_end='2026-01-01T00:01:00Z',lower=str(lo),upper=str(hi)))
   groups.append(dict(source_id=sid,dependence_group_id=g))
  q=dict(group_id=side,claims=claims,source_groups=groups)
  req[side]=dict(scenario_revision_id=side,frontier_request=q,receipt_sha256=M.F.sha(M.F.E.C.audit(q)))
 req['target_k']=str(k)
 return dict(version_request=req,version_receipt_sha256=M.F.sha(M.F.E.audit(req)),group_pairs=[dict(old_group_id=a,new_group_id=b) for a,b in pairs])
def query(name,pairs):return dict(name=name,pairs=[dict(old_group_id=a,new_group_id=b) for a,b in pairs])
def bind(f,qs,names=None):
 h=dict(paired=f,paired_sha256=M.F.sha(M.F.audit(f)),queries=qs)
 return dict(named_request=h,named_receipt_sha256=M.F.sha(M.audit(h)),query_names=names or [q['name'] for q in qs])
def fixture(common=False):
 a=[('A',0,0),('A',1,1),('B',1,1),('B',2,2),('C',0,0),('C',2,2)]
 if common:a.append(('C',1,1))
 return bind(make(a,a,[(k,k) for k in 'ABC']),[query(k,[(k,k)]) for k in 'ABC'])
def run(q,ok=True,path=I):
 r=subprocess.run([sys.executable,'-I','-B',str(path)],input=q if isinstance(q,bytes) else M.F.canon(q),capture_output=True,timeout=60)
 if ok:assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 assert r.returncode==2 and not r.stdout,(r.returncode,r.stderr)
def oracle(q,y):
 h=q['named_request'];f=h['paired'];names=sorted(q['query_names']);qs={x['name']:x['pairs'] for x in h['queries']}
 sides=[]
 for s in ['old','new']:
  v=f['version_request'][s]['frontier_request'];mapping={r['source_id']:r['dependence_group_id'] for r in v['source_groups']}
  sides.append([(mapping[r['source_id']],Fraction(r['lower']),Fraction(r['upper'])) for r in v['claims']])
 xs=sorted({x for rows in sides for _,a,b in rows for x in (a,b)})
 points=xs+[(a+b)/2 for a,b in zip(xs,xs[1:])]
 supports={}
 for m in range(1<<len(names)):
  subset=[n for i,n in enumerate(names) if m&(1<<i)]
  hit=[]
  for x in points:
   o,n=[{g for g,a,b in rows if a<=x<=b} for rows in sides]
   if all(all(p['old_group_id'] in o and p['new_group_id'] in n for p in qs[z]) for z in subset):hit.append(x)
  supports[m]=hit
 feasible={m for m,v in supports.items() if v}
 allmask=(1<<len(names))-1
 minimal={m for m in range(1,allmask+1) if m not in feasible and all(m^(1<<i) in feasible for i in range(len(names)) if m&(1<<i))}
 maximal={m for m in feasible if all(m|(1<<i) not in feasible for i in range(len(names)) if not m&(1<<i))}
 assert y['query_bit_order']==names and y['minimal_noncoexistent_masks']==sorted(minimal)
 assert {x['mask'] for x in y['maximal_coexistent']}==maximal
 assert y['coexistent_subset_count']==len(feasible)
 for v in y['maximal_coexistent']:
  w=v['witness_region'];assert w['lower_closed'] and w['upper_closed']
  x=Fraction(w['lower']);assert x in supports[v['mask']]
 for x in y['cardinality_histogram']:
  k=x['query_count'];assert x['coexistent_count']==sum(m.bit_count()==k for m in feasible)
  assert x['noncoexistent_count']==sum(m.bit_count()==k for m in supports if m not in feasible)
class Tests(unittest.TestCase):
 def test_pairwise_not_triple(self):
  q=fixture();y=run(q);oracle(q,y)
  self.assertEqual(y['minimal_noncoexistent_masks'],[7]);self.assertEqual({x['mask'] for x in y['maximal_coexistent']},{3,5,6})
  self.assertTrue(all(x['witness_region']['lower']==x['witness_region']['upper'] for x in y['maximal_coexistent']))
  q=fixture(True);y=run(q);oracle(q,y);self.assertEqual(y['minimal_noncoexistent_masks'],[]);self.assertEqual([x['mask'] for x in y['maximal_coexistent']],[7])
 def test_seeded(self):
  rng=random.Random(1819)
  for _ in range(20):
   a=[(f'o{i}',*sorted([rng.randint(-2,3),rng.randint(-2,3)])) for i in range(4)]
   b=[(f'n{i}',*sorted([rng.randint(-2,3),rng.randint(-2,3)])) for i in range(4)]
   pairs=[(f'o{i}',f'n{i}') for i in range(4)]
   q=bind(make(a,b,pairs),[query('q'+str(i),[pair]) for i,pair in enumerate(pairs)],['q3','q0','q1'])
   oracle(q,run(q))
 def test_empty_only(self):
  a=[('A',0,0),('B',1,1)];b=[('X',2,2),('Y',3,3)]
  q=bind(make(a,b,[('A','X'),('B','Y')]),[query('x',[('A','X')]),query('y',[('B','Y')])]);y=run(q);oracle(q,y);self.assertEqual(y['minimal_noncoexistent_masks'],[1,2]);self.assertEqual([x['mask'] for x in y['maximal_coexistent']],[0])
 def test_eight(self):
  a=[(f'A{i}',0,1) for i in range(8)];pairs=[(g,g) for g,_,_ in a];q=bind(make(a,a,pairs),[query(f'q{i}',[p]) for i,p in enumerate(pairs)])
  y=run(q);oracle(q,y);self.assertEqual(y['coexistent_subset_count'],256)
 def test_511_atoms(self):
  a=[(f'a{i}',4*i,4*i+1) for i in range(64)];b=[(f'b{i}',4*i+2,4*i+3) for i in range(64)];pairs=[(f'a{i}',f'b{i}') for i in range(64)]
  q=bind(make(a,b,pairs),[query('x',pairs[:8]),query('y',pairs[8:16])]);y=run(q);oracle(q,y);self.assertEqual(y['atom_count'],511)
 def test_refusals(self):
  q=fixture()
  for f in [lambda x:x.update(named_receipt_sha256='0'*64),lambda x:x.update(query_names=['A','A']),lambda x:x.update(query_names=['A','unknown']),lambda x:x.update(query_names=['A']),lambda x:x.update(extra=True)]:
   z=copy.deepcopy(q);f(z);run(z,False)
  raw=M.F.canon(q);n=4*1024*1024+1024;self.assertEqual(run(raw+b' '*(n-len(raw))),run(q))
  for raw in [b'{"x":1,"x":2}',b'\xff',b'{"x":1}',b' '*(n+1)]:run(raw,False)
 def test_dependency(self):
  with tempfile.TemporaryDirectory() as td:
   d=pathlib.Path(td)/'portable_lattice'/'l18';shutil.copytree(P.parent,d);marker=pathlib.Path(td)/'marker';p=d/'named-pair-support'/'named.py';p.write_bytes(p.read_bytes()+("\nopen("+repr(str(marker))+").close()\n").encode())
   run({},False,d/P.name/I.name);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
