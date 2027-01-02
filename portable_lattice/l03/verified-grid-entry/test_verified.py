import base64,contextlib,hashlib,importlib.util,io,itertools,json,os,py_compile,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
P=Path(__file__).resolve().parent;ROOT=P.parents[2]
A='portable_lattice/l03/uncertain-grid/uncertain_grid.py';R='portable_lattice/l03/grid_coverage.py';ENTRY='portable_lattice/l03/verified-grid-entry/verified_entry.py'
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def call(path,raw):return subprocess.run([sys.executable,'-I','-B',str(path)],input=raw,capture_output=True,timeout=30)
def valid(n,edges):
 return dict(start='2026-01-01T00:00:00Z',end=f'2026-01-01T00:00:{n:02d}Z',step_seconds=1,observations=[dict(id='r'+str(i),earliest=f'2026-01-01T00:00:{a:02d}Z',end_exclusive=f'2026-01-01T00:00:{b:02d}Z') for i,(a,b) in enumerate(edges)])
def maximum(n,edges,excluded=None):
 choices=[[None]+[i for i in range(n) if a<=i<b and i!=excluded] for a,b in edges]
 return max((len(set(x)-{None}) for x in itertools.product(*choices)),default=0)
def makecopy(root):
 for path in (A,R,ENTRY):
  dst=root/path;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/path,dst)
def marker_bytes(marker,n):
 b=("from pathlib import Path\nPath("+repr(str(marker))+").write_text('known benign marker')\n").encode()
 assert len(b)<n;return b+b'#'*(n-len(b))
def imported(path):
 spec=importlib.util.spec_from_file_location('reviewed_verified_entry_test',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
class Tests(unittest.TestCase):
 def parity(self,raw):
  a=call(ROOT/A,raw);b=call(ROOT/ENTRY,raw)
  self.assertEqual((b.returncode,b.stdout,b.stderr),(a.returncode,a.stdout,a.stderr));return b
 def test_fixture(self):
  r=self.parity((P/'example.json').read_bytes());self.assertEqual(r.stdout,(P/'example.expected.json').read_bytes())
 def test_independent_small_matching(self):
  rng=random.Random(307)
  for _ in range(20):
   n=rng.randrange(1,6);edges=[(a:=rng.randrange(n+1),rng.randrange(a+1,n+2)) for _ in range(rng.randrange(5))]
   r=self.parity(canon(valid(n,edges)));q=json.loads(r.stdout);K=maximum(n,edges)
   self.assertEqual(q['maximum_distinct_coverage'],K)
   for i,b in enumerate(q['buckets']):
    self.assertEqual(b['maximum_without_bucket'],maximum(n,edges,i))
 def test_refusals(self):
  for raw in (b'{}',b'{"start":1,"start":2}',b'\xff',b'{"step_seconds":1.0}',b'{"step_seconds":true}',b'{"step_seconds":NaN}',b' '*262145):
   r=self.parity(raw);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
 def test_zero_and_wire_bound(self):
  raw=canon(valid(0,[]));p=self.parity(raw);self.assertIsNone(json.loads(p.stdout)['maximum_coverage_fraction'])
  self.assertEqual(self.parity(raw+b' '*(262144-len(raw))).returncode,0)
 def test_altered_pins_never_execute(self):
  for target in (R,A):
   with tempfile.TemporaryDirectory() as d:
    root=Path(d);makecopy(root);mark=root/'marker'
    p=root/target;p.write_bytes(marker_bytes(mark,p.stat().st_size))
    r=call(root/ENTRY,(P/'example.json').read_bytes())
    self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(mark.exists())
 def test_cached_marker_ignored(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);makecopy(root);mark=root/'marker';p=root/R
   bad=root/'known-benign-marker.py';bad.write_bytes(marker_bytes(mark,p.stat().st_size))
   cache=Path(importlib.util.cache_from_source(str(p)));cache.parent.mkdir(parents=True,exist_ok=True)
   py_compile.compile(str(bad),cfile=str(cache),dfile=str(p),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
   self.assertTrue(cache.is_file())
   r=call(root/ENTRY,(P/'example.json').read_bytes());self.assertEqual((r.returncode,r.stdout,r.stderr),(0,(P/'example.expected.json').read_bytes(),b''));self.assertFalse(mark.exists())
 def test_after_preflight_original_alteration_does_not_activate(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);makecopy(root);mark=root/'marker';m=imported(root/ENTRY);original=m.pin_sources
   def changed():
    buffers=original()
    for rel in (A,R):
     p=root/rel;p.write_bytes(marker_bytes(mark,p.stat().st_size))
    return buffers
   stdout=io.StringIO();stdin=io.TextIOWrapper(io.BytesIO((P/'example.json').read_bytes()),encoding='utf-8')
   before=sys.path[:];prior=sys.modules.get('grid_coverage')
   with patch.object(m,'pin_sources',changed),patch.object(sys,'stdin',stdin),contextlib.redirect_stdout(stdout):
    self.assertEqual(m.main(),0)
   self.assertEqual(stdout.getvalue().encode(),(P/'example.expected.json').read_bytes())
   self.assertFalse(mark.exists());self.assertEqual(sys.path,before);self.assertIs(sys.modules.get('grid_coverage'),prior)
 def test_private_stage_cleanup(self):
  m=imported(ROOT/ENTRY);real=tempfile.TemporaryDirectory;paths=[]
  def record(*a,**k):
   stage=real(*a,**k);paths.append(Path(stage.name));return stage
  for raw,want in (((P/'example.json').read_bytes(),0),(b'{}',2)):
   stdin=io.TextIOWrapper(io.BytesIO(raw),encoding='utf-8')
   with patch.object(m.tempfile,'TemporaryDirectory',record),patch.object(sys,'stdin',stdin),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
    self.assertEqual(m.main(),want)
   self.assertFalse(paths[-1].exists())
 def test_preloaded_name_refused_without_mutation(self):
  from types import ModuleType
  m=imported(ROOT/ENTRY);sentinel=ModuleType('grid_coverage')
  with patch.dict(sys.modules,{'grid_coverage':sentinel}):
   out=io.StringIO()
   with contextlib.redirect_stderr(out):self.assertEqual(m.main(),2)
   self.assertIs(sys.modules['grid_coverage'],sentinel)
   self.assertEqual(out.getvalue(),'{"error":"DEPENDENCY_MISMATCH"}\n')
 def test_missing_pin(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);makecopy(root);(root/R).unlink()
   r=call(root/ENTRY,b'{}');self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
if __name__=='__main__':unittest.main(verbosity=2)
