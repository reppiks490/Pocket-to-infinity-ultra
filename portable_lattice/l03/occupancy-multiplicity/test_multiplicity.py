from pathlib import Path
from collections import Counter
import copy,hashlib,itertools,json,math,random,shutil,subprocess,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;CLI=HERE/'multiplicity.py';D=ROOT/'portable_lattice/l03/occupancy-spectrum/spectrum.py'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def call(path,q):return subprocess.run([sys.executable,'-I','-B',str(path)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=60)
def time(i):return f'2026-01-01T00:00:{i:02d}Z'
def scenario(n,edges,req=(),pro=()):
 return dict(grid_request=dict(start=time(0),end=time(n),step_seconds=1,observations=[dict(id=f'secret-o{i}',earliest=time(a),end_exclusive=time(b)) for i,(a,b) in enumerate(edges)]),required_bucket_indices=list(req),prohibited_bucket_indices=list(pro))
def make(q,k):
 p=call(D,q);assert p.returncode==0,p.stderr
 return dict(spectrum_request=q,spectrum_stdout_sha256=hashlib.sha256(p.stdout).hexdigest(),cardinality=k)
def oracle(n,edges,k,req=(),pro=()):
 opts=[range(a,min(b,n)) for a,b in edges]
 if any(not x for x in opts):return None
 c=Counter()
 for t in itertools.product(*opts):
  s=set(t)
  if len(s)!=k or not set(req)<=s or set(pro)&s:continue
  part=tuple(sorted(Counter(t).values(),reverse=True));c[part]+=1
 return c
class Multiplicity(unittest.TestCase):
 def check(self,n,edges,k,req=(),pro=()):
  q=make(scenario(n,edges,req,pro),k);p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''));r=json.loads(p.stdout);want=oracle(n,edges,k,req,pro)
  if want is None:self.assertIsNone(r['profiles']);self.assertEqual(r['classification'],'conditional_model_infeasible');return r
  self.assertEqual({tuple(x['positive_multiplicities']):x['assignment_count'] for x in r['profiles']},dict(want))
  for x in r['profiles']:
   v=x['positive_multiplicities'];self.assertEqual(x['peak_multiplicity'],max(v,default=0));self.assertEqual(x['multiply_occupied_points'],sum(i>1 for i in v));self.assertEqual(x['co_located_observation_pairs'],sum(math.comb(i,2) for i in v))
  self.assertNotIn(b'secret-',p.stdout);return r
 def test_same_occupied_set_different_multiplicity(self):
  a=self.check(2,[(0,1)]*3+[(1,2)],2);b=self.check(2,[(0,1)]*2+[(1,2)]*2,2)
  self.assertEqual(a['profiles'][0]['co_located_observation_pairs'],3);self.assertEqual(b['profiles'][0]['co_located_observation_pairs'],2)
 def test_seeded_tiny_tuple_oracle(self):
  rng=random.Random(535)
  for _ in range(20):
   n=rng.randrange(1,5);m=rng.randrange(5);edges=[(lambda a:(a,rng.randrange(a+1,n+1)))(rng.randrange(n)) for i in range(m)]
   req=[];pro=[]
   for i in range(n):
    z=rng.randrange(4)
    if z==1:req.append(i)
    if z==2:pro.append(i)
   self.check(n,edges,rng.randrange(min(n,m)+1),req,pro)
 def test_zero_and_unavailable(self):
  self.check(0,[],0);self.check(2,[(2,3)],0);self.check(2,[(0,2)],0);self.check(2,[(0,2)],1,(0,1),())
 def test_real_bound(self):
  q=make(scenario(12,[(0,12)]*6),2);p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''));r=json.loads(p.stdout)
  self.assertEqual(r['selected_cardinality_counts']['constrained_assignments'],math.comb(12,2)*(2**6-2))
  self.assertEqual(r['peak_dp_state_count'],math.comb(17,6))
 def test_refusal(self):
  q=make(scenario(2,[(0,2)]),1)
  for key,val in [('cardinality',True),('cardinality',2),('spectrum_stdout_sha256','0'*64),('extra',0)]:
   v=copy.deepcopy(q);v[key]=val;p=call(CLI,v);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for raw in (b'{"cardinality":1,"cardinality":2}',b'{"cardinality":-0}',b'\xff'):
   self.assertEqual(call(CLI,raw).returncode,2)
 def test_wire_bound(self):
  q=make(scenario(2,[(0,2)]),1);raw=canon(q);n=256*1024+1024
  self.assertEqual(call(CLI,raw+b' '*(n-len(raw))).returncode,0)
  self.assertEqual(call(CLI,raw+b' '*(n+1-len(raw))).returncode,2)
 def test_literal_and_nontrivial_profiles(self):
  r=self.check(3,[(0,3)]*4,2,(0,),())
  self.assertEqual({tuple(x['positive_multiplicities']) for x in r['profiles']},{(3,1),(2,2)})
  self.assertEqual(sum(x['assignment_count'] for x in r['profiles']),28)
 def test_preactivation_gate(self):
  q=make(scenario(2,[(0,2)]),1);deps=['grid_coverage.py','uncertain-grid/uncertain_grid.py','occupancy-bounds/occupancy_bounds.py','joint-occupancy/joint_occupancy.py','occupancy-spectrum/spectrum.py']
  with tempfile.TemporaryDirectory() as td:
   dst=Path(td)/'portable_lattice/l03';dst.mkdir(parents=True);local=dst/'occupancy-multiplicity/multiplicity.py';local.parent.mkdir();shutil.copyfile(CLI,local)
   for dep in deps:
    x=dst/dep;x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/'portable_lattice/l03'/dep,x)
   for dep in deps:
    x=dst/dep;b=x.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';x.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(local,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
    x.unlink();r=call(local,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));x.write_bytes(b)
if __name__=='__main__':unittest.main(verbosity=2)
