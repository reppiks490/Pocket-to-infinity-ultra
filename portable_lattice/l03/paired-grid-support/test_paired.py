from pathlib import Path
import copy,hashlib,itertools,json,random,shutil,subprocess,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[3]
DIR=Path(__file__).resolve().parent
CLI=DIR/'paired_grid.py'
D=ROOT/'portable_lattice/l03/occupancy-spectrum/spectrum.py'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def call(path,q):
 return subprocess.run([sys.executable,'-I','-B',str(path)],input=q if isinstance(q,bytes) else canon(q),capture_output=True)
def time(i):return f'2026-01-01T00:00:{i:02d}Z'
def scenario(n,edges,req=(),pro=()):
 return dict(grid_request=dict(start=time(0),end=time(n),step_seconds=1,observations=[dict(id=f'o{i}',earliest=time(a),end_exclusive=time(b)) for i,(a,b) in enumerate(edges)]),required_bucket_indices=list(req),prohibited_bucket_indices=list(pro))
def make(a,b,k):
 rows=[]
 for q in (a,b):
  p=call(D,q);assert p.returncode==0,p.stderr
  rows.append(dict(spectrum_request=q,spectrum_stdout_sha256=hashlib.sha256(p.stdout).hexdigest()))
 return dict(old=rows[0],new=rows[1],cardinality=k)
def tuples(q,k):
 g=q['grid_request'];n=int(g['end'][-3:-1]);edges=[range(int(r['earliest'][-3:-1]),min(n,int(r['end_exclusive'][-3:-1]))) for r in g['observations']]
 if any(not e for e in edges):return None
 return {t for t in itertools.product(*edges) if len(set(t))==k and set(q['required_bucket_indices'])<=set(t) and not set(q['prohibited_bucket_indices'])&set(t)}
class PairedTests(unittest.TestCase):
 def check(self,a,b,k):
  q=make(a,b,k);p=call(CLI,q);self.assertEqual(p.returncode,0,p.stderr);r=json.loads(p.stdout)
  x,y=tuples(a,k),tuples(b,k)
  if x is None or y is None:
   self.assertEqual(r['classification'],'conditional_model_infeasible');self.assertIsNone(r['paired']);return r
  X={frozenset(t) for t in x};Y={frozenset(t) for t in y};common=X&Y
  expected=dict(common_occupied_sets=len(common),old_only_occupied_sets=len(X-Y),new_only_occupied_sets=len(Y-X),old_assignments_on_common_sets=sum(frozenset(t) in common for t in x),new_assignments_on_common_sets=sum(frozenset(t) in common for t in y),common_labeled_assignments=len(x&y),old_only_labeled_assignments=len(x-y),new_only_labeled_assignments=len(y-x),old_occupied_sets=len(X),new_occupied_sets=len(Y),old_labeled_assignments=len(x),new_labeled_assignments=len(y),occupied_sets_supporting_common_labeled_assignments=len({frozenset(t) for t in x&y}))
  self.assertEqual(r['paired'],expected);return r
 def test_swap_counterexample(self):
  a=scenario(2,[(0,1),(1,2)]);b=scenario(2,[(1,2),(0,1)])
  r=self.check(a,b,2);self.assertEqual(r['paired']['common_occupied_sets'],1);self.assertEqual(r['paired']['common_labeled_assignments'],0)
  self.assertEqual(self.check(a,a,2)['paired']['common_labeled_assignments'],1)
 def test_seeded_direct_tuple_oracle(self):
  rng=random.Random(291)
  for _ in range(20):
   n=rng.randrange(1,5);m=rng.randrange(0,4)
   def side():
    edges=[(lambda a:(a,rng.randrange(a+1,n+1)))(rng.randrange(n)) for _ in range(m)]
    req=[];pro=[]
    for j in range(n):
     z=rng.randrange(4)
     if z==1:req.append(j)
     if z==2:pro.append(j)
    return scenario(n,edges,req,pro)
   self.check(side(),side(),rng.randrange(min(n,m)+1))
 def test_zero_and_unavailable(self):
  a=scenario(2,[(0,1)]);self.check(a,scenario(2,[(2,3)]),1)
  self.check(a,scenario(2,[(1,2)]),1)
  self.check(scenario(2,[]),scenario(2,[]),0)
  self.check(a,a,0)
 def test_literal_conflict(self):
  a=scenario(2,[(0,2)],(0,),());b=scenario(2,[(0,2)],(),(0,))
  self.check(a,b,1)
 def test_refusal(self):
  a=scenario(2,[(0,2)]);q=make(a,a,1)
  for mut in ('digest','roster','grid','k','extra'):
   z=copy.deepcopy(q)
   if mut=='digest':z['old']['spectrum_stdout_sha256']='0'*64
   if mut=='roster':
    b=copy.deepcopy(a);b['grid_request']['observations'][0]['id']='different';z=make(a,b,1)
   if mut=='grid':z=make(a,scenario(3,[(0,2)]),1)
   if mut=='k':z['cardinality']=True
   if mut=='extra':z['extra']=0
   p=call(CLI,z);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b'')
  for raw in (b'{"old":1,"old":2}',b'\xff',b'{"cardinality":-0}',b'{"cardinality":1.0}'):
   self.assertEqual(call(CLI,raw).returncode,2)
 def test_actual_full_bound(self):
  a=scenario(12,[(0,12)]*6);q=make(a,a,6);p=call(CLI,q);self.assertEqual(p.returncode,0,p.stderr);r=json.loads(p.stdout)
  import math
  w=math.prod(range(7,13));self.assertEqual(r['paired']['common_labeled_assignments'],w);self.assertEqual(r['paired']['common_occupied_sets'],math.comb(12,6));self.assertEqual(r['old']['selected_cardinality_counts']['constrained_assignments'],w)
 def test_wire_boundary_and_empty_grid(self):
  a=scenario(0,[]);q=make(a,a,0);p=call(CLI,q);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout)['paired']['common_labeled_assignments'],1)
  raw=canon(q);p=call(CLI,raw+b' '*(768*1024-len(raw)));self.assertEqual(p.returncode,0,p.stderr)
  p=call(CLI,raw+b' '*(768*1024+1-len(raw)));self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b'')
 def test_preactivation_gate(self):
  a=scenario(2,[(0,2)]);q=make(a,a,1)
  deps=['grid_coverage.py','uncertain-grid/uncertain_grid.py','occupancy-bounds/occupancy_bounds.py','joint-occupancy/joint_occupancy.py','occupancy-spectrum/spectrum.py']
  with tempfile.TemporaryDirectory() as td:
   dst=Path(td)/'portable_lattice/l03'
   dst.mkdir(parents=True);local=dst/'paired-grid-support/paired_grid.py';local.parent.mkdir();shutil.copyfile(CLI,local)
   for dep in deps:
    p=dst/dep;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/'portable_lattice/l03'/dep,p)
   for dep in deps:
    p=dst/dep;orig=p.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';p.write_bytes(marker+b' '*(len(orig)-len(marker)))
    r=call(local,q);self.assertEqual(r.returncode,2);self.assertEqual(r.stderr,b'{"error":"DEPENDENCY_MISMATCH"}\n');self.assertEqual(r.stdout,b'')
    p.unlink();r=call(local,q);self.assertEqual(r.returncode,2);self.assertEqual(r.stderr,b'{"error":"DEPENDENCY_MISMATCH"}\n');p.write_bytes(orig)
if __name__=='__main__':unittest.main()
