import sys,hashlib,json,itertools,subprocess,unittest,random,copy
from pathlib import Path
from types import ModuleType
from collections import Counter
P=Path(__file__).resolve().parent;ROOT=P.parents[2]
PINS=(
 ('portable_lattice/l07/ambiguity-explanation/ambiguity_explanation.py',11784,'d70307b9cc056630f7afb2a36a44b32c8ce8033e9b81b46451f2fa7ea29e85da'),
 ('portable_lattice/l07/candidate-delta/candidate_delta.py',7052,'4d487bd43f97730f8c8897f782d61a948512691d6f27b32da0d5e2f3436bf6e9'),
 ('portable_lattice/l07/candidate-overlap/overlap.py',6698,'d8f47ce9f057f16ce54486c3c345c96aeb09e57b89c98ee9ae825237527c9115'),
 ('portable_lattice/l07/chain-impact/chain_impact.py',7117,'07eb97729b050832c32677e13e8b6a6aac6b406530908b456ceb2811119dd3f4'),
 ('portable_lattice/l07/foreign_key_audit.py',5004,'38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'),
 ('portable_lattice/l07/group-candidate-support/group.py',7995,'35f9efbed7b3bbb9cf4cd6321ae7749f356e3c4fc20f6c19c168ec930666fe99'),
 ('portable_lattice/l07/typed-chain/typed_chain.py',5222,'5a426c804f5c880bb1639dd5dc4667d3ddfb4229676ce3d33a21a14fadc4ecc9'),
 )
# All fixed exact reviewed source bytes before loading F solely to construct
# the original producer fixture's nested receipts; tested F CLI separate.
checked={}
for path,n,h in PINS:
 b=(ROOT/path).read_bytes();assert len(b)==n and hashlib.sha256(b).hexdigest()==h;checked[path]=b
F='portable_lattice/l07/group-candidate-support/group.py'
m=ModuleType('reviewed_F');m.__file__=str(ROOT/F);exec(compile(checked[F],m.__file__,'exec'),m.__dict__)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def cli(path,q):return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q),capture_output=True,timeout=120)
def impact(before,after):
 n=len(before);children=[dict(cid=f'child{i}',ref=f'k{i}') for i in range(n)]
 def snap(groups):
  parents=[dict(k=i,pid=f'T{i}') for i in range(1,7)]
  bridges=[dict(bid=f'B{i}-{j}',k=f'k{i}',target=t) for i,g in enumerate(groups) for j,t in enumerate(g)]
  return dict(bridges=bridges,parents=parents)
 return dict(children=children,child_identity_keys=['cid'],terminal_identity_keys=['pid'],child_keys=['ref'],bridge_keys=['k'],bridge_parent_keys=['target'],parent_keys=['k'],before=snap(before),after=snap(after))
def bind(imp,group=None,pairs=None):
 c=dict(impact=imp,impact_sha256=m.C.sha(m.C.B.audit(imp)),bridge_identity_keys=['bid'])
 d=dict(explanation=c,explanation_sha256=m.C.sha(m.C.audit(c)))
 ids=[m.C.sha(m.C._key(x,imp['child_identity_keys'])[1]) for x in imp['children']]
 group=ids if group is None else group
 e=dict(delta=d,delta_sha256=m.C.sha(m.D.audit(d)),pairs=[list(x) for x in itertools.combinations(group,2)] if pairs is None else pairs)
 return dict(overlap=e,overlap_sha256=m.C.sha(m.E.audit(e)),group=group)
def wrap(q):
 p=cli(ROOT/F,q);assert p.returncode==0,p.stderr
 return dict(group_request=q,f_stdout_sha256=sha(p.stdout))
def example():return json.loads((P/'example.json').read_bytes())
def oracle(sets):
 n=len(sets);full=(1<<n)-1;ways={}
 for mask in range(full+1):
  group=[sets[i] for i in range(n) if mask&(1<<i)]
  ways[mask]=sum(len(set(x))==len(x) for x in itertools.product(*group))
 return ways
class Tests(unittest.TestCase):
 def good(self,q,sets_by_side=None):
  p=cli(P/'feasibility.py',q);self.assertEqual((p.returncode,p.stderr),(0,b''));r=json.loads(p.stdout)
  if sets_by_side:
   imp=q['group_request']['overlap']['delta']['explanation']['impact']
   ids=[m.C.sha(m.C._key(x,imp['child_identity_keys'])[1]) for x in imp['children']]
   order=[ids.index(i) for i in sorted(ids)]
   for side,sets in zip(('before','after'),sets_by_side):
    ordered=[sets[i] for i in order];ways=oracle(ordered);got=r['snapshots'][side]
    self.assertEqual({x['mask']:x['injective_count'] for x in got['subset_counts']},ways)
    self.assertEqual(got['full_injective_count'],ways[(1<<len(sets))-1])
    bad=[mask for mask in range(1,1<<len(sets)) if len(set.union(*(set(ordered[i]) for i in range(len(sets)) if mask&(1<<i))))<mask.bit_count()]
    minimal=[i for i in bad if not any(j!=i and j&i==j for j in bad)]
    self.assertEqual([x['mask'] for x in got['minimal_deficient_subsets']],minimal)
  return r
 def refuse(self,q):
  r=cli(P/'feasibility.py',q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_falsifier(self):
  a=[[1,2]]*3;b=[[1,2,3]]*3
  r=self.good(example(),(a,b));self.assertEqual(r['snapshots']['before']['full_injective_count'],0);self.assertEqual(r['snapshots']['after']['full_injective_count'],6)
 def test_pairwise_not_global_can_assign_distinct(self):
  a=[[1,2],[2,3],[1,3]];b=[[1,2],[1,3],[1,4]]
  r=self.good(wrap(bind(impact(a,b))),(a,b));self.assertEqual(r['snapshots']['before']['full_injective_count'],2)
 def test_four_way_subset(self):
  a=[[1,2],[1,2],[1,2],[1,3,4]];b=[[1,2],[1,3],[2,4],[3,4]]
  self.good(wrap(bind(impact(a,b))),(a,b))
 def test_withheld(self):
  imp=impact([[1,2]]*3,[[1,2]]*3);imp['after']['bridges'][0]['bid']=None
  r=self.good(wrap(bind(imp)));self.assertEqual(r['comparison'],'withheld');self.assertIsNone(r['snapshots'])
 def test_stale_receipt(self):
  q=example();q['f_stdout_sha256']='0'*64;self.refuse(q)
 def test_order(self):
  q=example();r=self.good(q);f=q['group_request'];f['group'].reverse();s=self.good(wrap(f));self.assertEqual(r['snapshots'],s['snapshots'])
 def test_typed_bool_integer(self):
  a=[[1,2,3]]*3;imp=impact(a,a)
  for side in ('before','after'):
   imp[side]['parents'][0]['pid']=True;imp[side]['parents'][1]['pid']=1;imp[side]['parents'][2]['pid']=1.0
  r=self.good(wrap(bind(imp)),(a,a));self.assertEqual(r['snapshots']['before']['full_injective_count'],6)
 def test_seeded(self):
  rng=random.Random(107)
  for _ in range(6):
   n=rng.choice((3,4));sides=[[rng.sample(range(1,7),rng.randrange(2,5)) for i in range(n)] for j in range(2)]
   self.good(wrap(bind(impact(*sides))),sides)
 def test_no_witness_or_values(self):
  p=cli(P/'feasibility.py',example());self.assertEqual(p.returncode,0)
  for s in (b'child_identity_sha256',b'first_witness',b'child0',b'B0-',b'"T1"'):self.assertNotIn(s,p.stdout)
 def test_exact_256_terminal_boundary(self):
  imp=impact([[1,2]]*4,[[1,2]]*4)
  for child in imp['children']:child['ref']='k0'
  for side in ('before','after'):
   imp[side]['parents']=[dict(k=i,pid='T'+str(i)) for i in range(256)]
   imp[side]['bridges']=[dict(bid='B'+str(i),k='k0',target=i) for i in range(256)]
  q=wrap(bind(imp));r=self.good(q)
  for side in ('before','after'):
   g=r['snapshots'][side];self.assertEqual(g['terminal_union_count'],256);self.assertEqual(g['full_injective_count'],256*255*254*253)
 def test_raw_transport(self):
  for raw in (b'{"group_request":{},"group_request":{}}',b'{"group_request":NaN}',bytes([255])):
   p=subprocess.run([sys.executable,'-I','-B',str(P/'feasibility.py')],input=raw,capture_output=True)
   self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_malformed(self):
  for q in ({},dict(example(),extra=True),dict(example(),f_stdout_sha256=1)):
   self.refuse(q)
if __name__=='__main__':unittest.main(verbosity=2)
