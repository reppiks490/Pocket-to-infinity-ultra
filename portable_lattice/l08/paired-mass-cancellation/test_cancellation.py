import copy,hashlib,json,subprocess,sys,unittest,random,tempfile
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2]
B=P.parent/'reverse-mass-bounds'/'reverse_mass_bounds.py';C=P.parent/'common-mass'/'common_mass.py';G=P.parent/'target-interval-reconciliation'/'interval_reconciliation.py';A=P.parent/'grouped-target-constraints'/'grouped_constraints.py';M=P.parent/'explicit-mass-membership'/'membership.py';H=P/'cancellation.py'
PINS={
 'portable_lattice/l08/common-mass/common_mass.py':'721b6ff4fb3832d0e6e8e8e6d3fba18dc77ace8814144a451e657000fc50451f',
 'portable_lattice/l08/crosswalk.py':'c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee',
 'portable_lattice/l08/explicit-mass-membership/membership.py':'c94cc8a6f23674e2681667b61c33c5069e8c03520602394aaba18879f061607e',
 'portable_lattice/l08/grouped-target-constraints/grouped_constraints.py':'2096a314c90c18dfb8ad91aab0c20d2cf2d1e4b7fc80d5287020fbac93231739',
 'portable_lattice/l08/reverse-mass-bounds/reverse_mass_bounds.py':'0385bfdbf03aa3c24993423b1d0f323fda0a81c5553d96aee1ce79eafad622c7',
 'portable_lattice/l08/target-interval-reconciliation/interval_reconciliation.py':'803073ddfddcce88c4fd8629c99efe115b4642cc6fdda16b2270184eade14681'}
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def cli(path,q=None,raw=None):
 return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q) if raw is None else raw,capture_output=True,timeout=100)
def run(path,q):
 p=cli(path,q);assert p.returncode==0,p.stderr;return json.loads(p.stdout)
def digest(q):return sha(canon(q))
def domain(src=None, bounds=None, assignments=None, targets=None, totals=None, target_bounds=None, total_bounds=(1,1),rules=None):
 assert all(sha((ROOT/p).read_bytes())==h for p,h in PINS.items())
 src=['a','b','c'] if src is None else src
 bounds=[(0,1)]*len(src) if bounds is None else bounds
 assignments={'before':['x','x','y'],'after':['x','y','x']} if assignments is None else assignments
 targets=['x','y'] if targets is None else targets
 totals=[0,1] if totals is None else totals
 target_bounds=[(0,1)]*len(targets) if target_bounds is None else target_bounds
 bs=[dict(category=k,lower=l,upper=h) for k,(l,h) in zip(src,bounds)]
 c=dict(source_vocab=src,source_bounds=bs)
 for i,s in enumerate(('before','after'),1):
  v='v'+str(i);mapping=dict(source_vocab=src,target_vocab=targets,selected_version=v,cardinality='many_to_one',edges=[dict(source=k,target=t,version=v) for k,t in zip(src,assignments[s])])
  ts=[dict(category=k,count=n) for k,n in zip(targets,totals)]
  report=run(B,dict(mapping=mapping,target_totals=ts,source_bounds=bs))
  c[s]=dict(mapping=mapping,target_totals=ts,receipt_sha256=digest(report))
 g=dict(common_request=c,common_receipt_sha256=digest(run(C,c)),target_intervals={s:[dict(category=k,lower=l,upper=h) for k,(l,h) in zip(targets,target_bounds)] for s in ('before','after')},total_mass_interval=dict(lower=total_bounds[0],upper=total_bounds[1]))
 rules=rules or [dict(name='all',side='before',categories=targets,lower=total_bounds[0],upper=total_bounds[1])]
 a=dict(interval_request=g,interval_receipt_sha256=digest(run(G,g)),constraints=rules)
 return a
def bind(a,left,right):
 ap=digest(run(A,a));q=dict(grouped_request=a,grouped_receipt_sha256=ap)
 for name,vals in [('left',left),('right',right)]:
  prop=[dict(category=k,count=v) for k,v in vals]
  q[name]=dict(proposal=prop,membership_receipt_sha256=digest(run(M,dict(grouped_request=a,grouped_receipt_sha256=ap,proposal=prop))))
 return q
def units(s):return [(k,int(k==s)) for k in 'abc']
def check(q,r):
 a=q['grouped_request'];c=a['interval_request']['common_request'];idn=lambda k:(type(k).__name__,k)
 x={idn(t['category']):t['count'] for t in q['left']['proposal']};y={idn(t['category']):t['count'] for t in q['right']['proposal']}
 delta={k:y[k]-x[k] for k in x}
 moved=sum(n for n in delta.values() if n>0);assert moved==-sum(n for n in delta.values() if n<0)
 assert r['comparison']=='compared' and r['movement']['source_moved_mass']==moved
 for s in ('before','after'):
  m={idn(t['source']):idn(t['target']) for t in c[s]['mapping']['edges']}
  xs={idn(t):0 for t in c[s]['mapping']['target_vocab']};ys=xs.copy()
  for k in x:xs[m[k]]+=x[k];ys[m[k]]+=y[k]
  visible=sum(max(0,ys[k]-xs[k]) for k in xs)
  assert r['movement']['versions'][s]['projected_moved_mass']==visible
  assert r['movement']['versions'][s]['within_target_cancellation_mass']==moved-visible
  assert r['movement']['versions'][s]['changed_target_count']==sum(xs[k]!=ys[k] for k in xs)
class Tests(unittest.TestCase):
 def test_falsifier(self):
  a=domain()
  q=bind(a,units('a'),units('b'));r=run(H,q);check(q,r)
  self.assertEqual([r['movement']['versions'][s]['projected_moved_mass'] for s in ('before','after')],[0,1])
  q=bind(a,units('a'),units('c'));r=run(H,q);check(q,r)
  self.assertEqual([r['movement']['versions'][s]['projected_moved_mass'] for s in ('before','after')],[1,0])
 def test_nonmember_and_unequal(self):
  q=bind(domain(rules=[dict(name='y',side='before',categories=['y'],lower=1,upper=1)]),units('a'),units('c'))
  r=run(H,q);self.assertEqual(r['comparison'],'withheld_nonmember');self.assertIsNone(r['movement'])
  q=bind(domain(total_bounds=(0,1)),[(k,0) for k in 'abc'],units('c'));r=run(H,q)
  self.assertEqual(r['comparison'],'withheld_unequal_total');self.assertIsNone(r['movement'])
 def test_seeded(self):
  rng=random.Random(812);a=domain(total_bounds=(0,2),target_bounds=[(0,2)]*2)
  for _ in range(8):
   n=rng.randrange(3);x=rng.sample(list('abc'),n);y=rng.sample(list('abc'),n)
   q=bind(a,[(k,int(k in x)) for k in 'abc'],[(k,int(k in y)) for k in 'abc']);check(q,run(H,q))
 def test_typed_256(self):
  src=[False,0,0.0,'0'];targets=['x','y'];a=domain(src,[(0,3)]*4,{'before':['x','x','y','y'],'after':['x','y','x','y']},targets,[2,2],[(0,6)]*2,(0,12))
  q=bind(a,list(zip(src,[0,2,1,1])),list(zip(src,[1,1,0,2])));r=run(H,q);check(q,r)
  self.assertEqual(r['candidate_vector_count'],256)
  z=copy.deepcopy(q);z['left']['proposal'][2]['category']=-0.0
  p=cli(H,z);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_exact_large_mass(self):
  n=2**53+1
  a=domain(bounds=[(n,n+1),(0,1),(0,1)],totals=[n,1],target_bounds=[(n,n+1),(0,1)],total_bounds=(n+1,n+1))
  q=bind(a,[('a',n),('b',1),('c',0)],[('a',n+1),('b',0),('c',0)])
  r=run(H,q);check(q,r);self.assertEqual(r['movement']['source_moved_mass'],1)
  self.assertEqual([r['movement']['versions'][s]['projected_moved_mass'] for s in ('before','after')],[0,1])
 def test_overlapping_group_counts(self):
  a=domain(rules=[dict(name='all',side='before',categories=['x','y'],lower=1,upper=1),dict(name='x',side='after',categories=['x'],lower=0,upper=1)])
  r=run(H,bind(a,units('a'),units('b')))
  self.assertEqual(r['movement']['group_changed_count'],1);self.assertEqual(r['movement']['group_unchanged_count'],1)
 def test_no_echo_and_identity(self):
  a=domain();q=bind(a,units('a'),units('a'));p=cli(H,q)
  self.assertEqual(p.returncode,0);r=json.loads(p.stdout);self.assertEqual(r['movement']['source_moved_mass'],0)
  for b in (b'"category"',b'"proposal"',b'"a"',b'"b"',b'"c"',b'"x"',b'"y"'):self.assertNotIn(b,p.stdout)
 def test_refusal(self):
  q=bind(domain(),units('a'),units('c'))
  for f in [lambda z:z['left'].update(membership_receipt_sha256='0'*64),lambda z:z['right']['proposal'].pop(),lambda z:z['left']['proposal'][0].update(count=True),lambda z:z.update(extra=0),lambda z:z.update(grouped_receipt_sha256='0'*64)]:
   z=copy.deepcopy(q);f(z);p=cli(H,z);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for raw in [b'{"a":1,"a":2}',b'\xff',b'{"a":NaN}']:
   p=cli(H,raw=raw);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_pin_refusal(self):
  q=bind(domain(),units('a'),units('b'))
  for path in PINS:
   with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);marker=d/'marker'
    for rel in [*PINS,str(H.relative_to(ROOT))]:
     x=d/rel;x.parent.mkdir(parents=True,exist_ok=True);x.write_bytes((ROOT/rel).read_bytes())
    (d/path).write_text(f'from pathlib import Path\nPath({str(marker)!r}).write_text("activated")\n')
    p=cli(d/H.relative_to(ROOT),q);self.assertEqual((p.returncode,p.stdout),(2,b''));self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
