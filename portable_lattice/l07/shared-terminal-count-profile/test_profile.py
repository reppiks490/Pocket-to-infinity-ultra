import hashlib,json,itertools,subprocess,unittest,random,sys,copy,math,tempfile
from pathlib import Path
from types import ModuleType
P=Path(__file__).resolve().parent; ROOT=P.parents[2]
F='portable_lattice/l07/group-candidate-support/group.py'
G='portable_lattice/l07/distinct-terminal-feasibility/feasibility.py'
PINS={
 'portable_lattice/l07/ambiguity-explanation/ambiguity_explanation.py':'d70307b9cc056630f7afb2a36a44b32c8ce8033e9b81b46451f2fa7ea29e85da',
 'portable_lattice/l07/candidate-delta/candidate_delta.py':'4d487bd43f97730f8c8897f782d61a948512691d6f27b32da0d5e2f3436bf6e9',
 'portable_lattice/l07/candidate-overlap/overlap.py':'d8f47ce9f057f16ce54486c3c345c96aeb09e57b89c98ee9ae825237527c9115',
 'portable_lattice/l07/chain-impact/chain_impact.py':'07eb97729b050832c32677e13e8b6a6aac6b406530908b456ceb2811119dd3f4',
 'portable_lattice/l07/foreign_key_audit.py':'38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17',
 F:'35f9efbed7b3bbb9cf4cd6321ae7749f356e3c4fc20f6c19c168ec930666fe99',
 G:'84aad0e58009bbd4f96463d387cab0f72c66eb7ebbdbb1a6c992c4bc2036cb10',
 'portable_lattice/l07/typed-chain/typed_chain.py':'5a426c804f5c880bb1639dd5dc4667d3ddfb4229676ce3d33a21a14fadc4ecc9'}
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def cli(path,q=None,raw=None):
 return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q) if raw is None else raw,capture_output=True,timeout=240)
def fixture(before,after,withheld=False,cap=False):
 checked={p:(ROOT/p).read_bytes() for p in PINS}
 assert all(sha(b)==PINS[p] for p,b in checked.items())
 m=ModuleType('reviewed_F');m.__file__=str(ROOT/F);exec(compile(checked[F],m.__file__,'exec'),m.__dict__)
 n=len(before);children=[dict(cid=f'child{i}',ref=f'k{i}') for i in range(n)]
 def snap(groups):
  parents=[dict(k=i,pid=f'T{i}') for i in range(1,7)]
  bridges=[dict(bid=f'B{i}-{j}',k=f'k{i}',target=t) for i,g in enumerate(groups) for j,t in enumerate(g)]
  if cap:
   parents=[dict(k=i,pid=f'T{i}') for i in range(256)]
   bridges=[dict(bid=f'B{i}',k='k0',target=i) for i in range(256)]
  return dict(bridges=bridges,parents=parents)
 if cap:
  for x in children:x['ref']='k0'
 imp=dict(children=children,child_identity_keys=['cid'],terminal_identity_keys=['pid'],child_keys=['ref'],bridge_keys=['k'],bridge_parent_keys=['target'],parent_keys=['k'],before=snap(before),after=snap(after))
 if withheld:imp['after']['bridges'][0]['bid']=None
 c=dict(impact=imp,impact_sha256=m.C.sha(m.C.B.audit(imp)),bridge_identity_keys=['bid'])
 d=dict(explanation=c,explanation_sha256=m.C.sha(m.C.audit(c)))
 ids=[m.C.sha(m.C._key(x,imp['child_identity_keys'])[1]) for x in children]
 e=dict(delta=d,delta_sha256=m.C.sha(m.D.audit(d)),pairs=[list(x) for x in itertools.combinations(ids,2)])
 f=dict(overlap=e,overlap_sha256=m.C.sha(m.E.audit(e)),group=ids)
 fr=cli(ROOT/F,f);assert fr.returncode==0,fr.stderr
 g=dict(group_request=f,f_stdout_sha256=sha(fr.stdout))
 gr=cli(ROOT/G,g);assert gr.returncode==0,gr.stderr
 return dict(feasibility_request=g,g_stdout_sha256=sha(gr.stdout),minimum_shared=0,maximum_shared=0),[ids.index(i) for i in sorted(ids)]
def oracle(groups):
 gs=[set(s) for s in groups];n=len(gs);out={}
 for m in range(1<<n):
  axes=[gs[i] for i in range(n) if m>>i&1];hist=[0]*(len(axes)+1)
  for seq in itertools.product(*axes):
   if len(set(seq))==len(seq):
    k=sum(sum(t in g for g in gs)>1 for t in seq)
    hist[k]+=1
  out[m]=hist
 return out
def invoke(q):
 p=cli(P/'profile.py',q)
 assert p.returncode==0,p.stderr
 return json.loads(p.stdout)
def read_example(name='example.json'):return json.loads((P/name).read_bytes())
class Test(unittest.TestCase):
 def test_falsifier(self):
  q,order=fixture([[1,1],[2,2],[3,3]],[[1,2],[2,2],[3,3]])
  r=invoke(q);self.assertEqual(r['comparison'],'compared')
  for side,expected in [('before',[1,0,0,0]),('after',[0,1,0,0])]:
   s=r['snapshots'][side];self.assertEqual(s['full_shared_count_profile'],expected)
   self.assertEqual(s['full_total'],1)
  self.assertEqual(r['snapshots']['before']['full_allowed'],1);self.assertEqual(r['snapshots']['after']['full_allowed'],0)
 def test_direct_oracles(self):
  rng=random.Random(309)
  for _ in range(4):
   n=rng.choice((3,4));ss=[[rng.sample(range(1,7),rng.randrange(2,5)) for i in range(n)] for j in range(2)]
   q,order=fixture(*ss);q['maximum_shared']=n;r=invoke(q)
   for side,groups in zip(('before','after'),ss):
    expected=oracle([groups[i] for i in order]);actual=r['snapshots'][side]
    self.assertEqual({x['mask']:x['shared_count_profile'] for x in actual['subset_profiles']},expected)
    self.assertEqual(actual['full_allowed'],sum(expected[(1<<n)-1]))
 def test_withheld(self):
  q,_=fixture([[1,2]]*3,[[1,2]]*3,withheld=True)
  r=invoke(q);self.assertEqual(r['comparison'],'withheld');self.assertIsNone(r['snapshots'])
 def test_zero_infeasible_not_withheld(self):
  q,_=fixture([[1,2]]*3,[[1,2,3]]*3);q['minimum_shared']=3;q['maximum_shared']=3
  r=invoke(q);self.assertEqual(r['snapshots']['before']['full_total'],0)
  self.assertEqual(r['snapshots']['before']['full_allowed'],0)
  self.assertEqual(r['snapshots']['after']['full_allowed'],6)
 def test_bounds_and_stale(self):
  q=read_example()
  for change in [dict(minimum_shared=True),dict(minimum_shared=2,maximum_shared=1),dict(maximum_shared=4),dict(g_stdout_sha256='0'*64),dict(extra=None)]:
   z=dict(q,**change);r=cli(P/'profile.py',z);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_raw(self):
  for raw in [b'{"a":1,"a":2}',b'{"a":NaN}',bytes([255])]:
   r=cli(P/'profile.py',raw=raw);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_exact_capacity(self):
  q,_=fixture([[1,2]]*4,[[1,2]]*4,cap=True);q['minimum_shared']=4;q['maximum_shared']=4
  r=invoke(q);n=256*255*254*253
  self.assertEqual(r['snapshots']['before']['full_shared_count_profile'],[0,0,0,0,n])
  self.assertEqual(r['snapshots']['before']['full_allowed'],n)
 def test_dependency_mismatch_pre_activation(self):
  for rel in PINS:
   with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);marker=root/'activated'
    for path in [*PINS,'portable_lattice/l07/shared-terminal-count-profile/profile.py']:
     dst=root/path;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes((ROOT/path).read_bytes())
    (root/rel).write_text(f'from pathlib import Path\nPath({str(marker)!r}).write_text("activated")\n')
    r=cli(root/'portable_lattice/l07/shared-terminal-count-profile/profile.py',read_example())
    self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
    self.assertFalse(marker.exists())
 def test_no_identity_echo(self):
  p=cli(P/'profile.py',read_example());self.assertEqual(p.returncode,0)
  for s in (b'child0',b'B0-',b'"T1"',b'first_witness',b'child_identity_sha256'):self.assertNotIn(s,p.stdout)
if __name__=='__main__':unittest.main()
