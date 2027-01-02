from pathlib import Path
import copy,hashlib,json,subprocess,sys,unittest,random,tempfile,shutil,itertools
from collections import Counter
HERE=Path(__file__).resolve().parent;G=HERE.parent/'target-interval-reconciliation/interval_reconciliation.py';CLI=HERE/'grouped_constraints.py'
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def run(path,q):return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q),capture_output=True,timeout=30)
def req(groups=None):
 q=json.loads((HERE/'base.json').read_bytes());p=run(G,q);assert p.returncode==0,p.stderr
 return dict(interval_request=q,interval_receipt_sha256=hashlib.sha256(p.stdout.rstrip(b'\n')).hexdigest(),constraints=groups or [dict(name='left',side='before',categories=['y'],lower=1,upper=1),dict(name='right',side='after',categories=['y'],lower=1,upper=1)])
class T(unittest.TestCase):
 def check(self,q):
  p=run(CLI,q);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(p.stderr,b'');return json.loads(p.stdout)
 def test_disjoint_individual_support(self):
  r=self.check(req());self.assertEqual(r['base_joint_vector_count'],3);self.assertEqual(r['joint_accepted_vector_count'],0);self.assertEqual([x['accepted_vector_count'] for x in r['constraints']],[1,1]);self.assertEqual({tuple(x['group_sums']):x['vector_count'] for x in r['joint_spectrum']},{(0,0):1,(1,0):1,(0,1):1})
 def test_overlap_and_redundant_total(self):
  q=req([dict(name='all',side='before',categories=['x','y'],lower=1,upper=1),dict(name='x',side='before',categories=['x'],lower=1,upper=1)])
  r=self.check(q);self.assertEqual(r['joint_accepted_vector_count'],2);self.assertEqual([x['accepted_vector_count'] for x in r['constraints']],[3,2]);self.assertEqual({tuple(x['group_sums']):x['vector_count'] for x in r['joint_spectrum']},{(1,0):1,(1,1):2})
 def test_invalid(self):
  for patch in (dict(categories=['y','y']),dict(categories=['unknown']),dict(lower=True),dict(side='other'),dict(lower=2,upper=1),dict(categories=[])):
   q=req();q['constraints'][0].update(patch);p=run(CLI,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
  q=req();q['interval_receipt_sha256']='0'*64;p=run(CLI,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_boundaries(self):
  q=req();q['constraints']=[dict(name='c'+str(i),side='before',categories=['x','y'],lower=0,upper=6*((1<<63)-1)) for i in range(4)]
  r=self.check(q);self.assertEqual(r['joint_accepted_vector_count'],3);q['constraints'].append(dict(q['constraints'][0],name='excess'));self.assertEqual(run(CLI,q).returncode,2)
 def test_seeded_direct_oracle(self):
  rng=random.Random(97)
  for _ in range(16):
   # Three equally admitted hypothetical unit vectors, independent direct projection.
   rules=[]
   for i in range(rng.randrange(1,5)):
    side=rng.choice(["before","after"]);keys=rng.choice([["x"],["y"],["x","y"]]);lo=rng.randrange(2);hi=rng.randrange(lo,2)
    rules.append(dict(name=str(i),side=side,categories=keys,lower=lo,upper=hi))
   got=self.check(req(rules));want=Counter();mask=Counter()
   for before,after in [("x","x"),("x","y"),("y","x")]:
    v=tuple(int((before if r["side"]=="before" else after) in r["categories"]) for r in rules)
    want[v]+=1;mask[tuple(r["lower"]<=n<=r["upper"] for n,r in zip(v,rules))]+=1
   self.assertEqual({tuple(x["group_sums"]):x["vector_count"] for x in got["joint_spectrum"]},want)
   self.assertEqual({tuple(x["satisfied"]):x["vector_count"] for x in got["constraint_mask_counts"]},mask)
   self.assertEqual(got["joint_accepted_vector_count"],mask[(True,)*len(rules)])
 def test_full_vector_cap_typed(self):
  src=['synthetic-hidden-'+str(i) for i in range(4)];targets=[False,0,0.0,"0"]
  bounds=[dict(category=x,lower=0,upper=3) for x in src]
  common=dict(source_vocab=src,source_bounds=bounds);B=HERE.parent/'reverse-mass-bounds/reverse_mass_bounds.py';C=HERE.parent/'common-mass/common_mass.py'
  for side,version,assigned in (("before","v1",targets),("after","v2",targets[::-1])):
   mapping=dict(source_vocab=src,target_vocab=targets,selected_version=version,cardinality="many_to_one",edges=[dict(source=s,target=t,version=version) for s,t in zip(src,assigned)])
   totals=[dict(category=t,count=1) for t in targets]
   b=run(B,dict(mapping=mapping,target_totals=totals,source_bounds=bounds));self.assertEqual(b.returncode,0,b.stderr)
   common[side]=dict(mapping=mapping,target_totals=totals,receipt_sha256=hashlib.sha256(b.stdout.rstrip(b'\n')).hexdigest())
  c=run(C,common);self.assertEqual(c.returncode,0,c.stderr)
  g=dict(common_request=common,common_receipt_sha256=hashlib.sha256(c.stdout.rstrip(b'\n')).hexdigest(),target_intervals={s:[dict(category=t,lower=0,upper=3) for t in targets] for s in ("before","after")},total_mass_interval=dict(lower=0,upper=12))
  b=run(G,g);self.assertEqual(b.returncode,0,b.stderr)
  rules=[dict(name="typed",side="before",categories=[False,0],lower=2,upper=2),dict(name="overlap",side="after",categories=[0,0.0],lower=3,upper=3)]
  q=dict(interval_request=g,interval_receipt_sha256=hashlib.sha256(b.stdout.rstrip(b'\n')).hexdigest(),constraints=rules);r=self.check(q)
  want=Counter((a+b,b+c) for a,b,c,d in itertools.product(range(4),repeat=4))
  self.assertEqual(r["base_joint_vector_count"],256);self.assertEqual({tuple(x["group_sums"]):x["vector_count"] for x in r["joint_spectrum"]},want);self.assertEqual(r["joint_accepted_vector_count"],want[(2,3)]);self.assertNotIn("synthetic-hidden",json.dumps(r))
 def test_dependency_tamper(self):
  q=req()
  with tempfile.TemporaryDirectory() as d:
   dst=Path(d)/"portable_lattice";shutil.copytree(HERE.parent,dst/"l08")
   cli=dst/"l08/grouped-target-constraints/grouped_constraints.py"
   for dep in ("crosswalk.py","common-mass/common_mass.py","reverse-mass-bounds/reverse_mass_bounds.py","target-interval-reconciliation/interval_reconciliation.py"):
    file=dst/"l08"/dep;b=file.read_bytes();file.write_bytes(b'raise RuntimeError("MUST_NOT_EXECUTE")\n'+b[38:])
    r=run(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));file.write_bytes(b)
if __name__=='__main__':unittest.main(verbosity=2)
