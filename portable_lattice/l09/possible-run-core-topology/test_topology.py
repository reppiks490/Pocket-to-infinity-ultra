import copy,hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'topology.py';Q=ROOT/'portable_lattice/l09/range-qualified-mask-runs/qualified_runs.py';E=ROOT/'portable_lattice/l09/run-fragment-transport/run_transport.py'
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=180)
def fixture(n):return json.loads((P/f'example-{n}.json').read_bytes())
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''),r.stderr);return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_CORE_TOPOLOGY"}\n'))
 def forced(self,n):return self.good(fixture(n))['by_mask_class']['forced']
 def test_equal_totals_different_bridge(self):
  a=self.forced('bridge-tail');b=self.forced('bridge-long')
  for x in (a,b):
   self.assertEqual((x['guaranteed_run_count'],x['guaranteed_seconds'],x['possible_run_count'],x['possible_seconds']),(2,2,1,4))
  self.assertEqual((a['segment_seconds']['interior_bridge'],a['segment_seconds']['trailing_extension']),(1,1));self.assertEqual((b['segment_seconds']['interior_bridge'],b['segment_seconds']['trailing_extension']),(2,0))
  self.assertEqual(a['runs'][0]['guaranteed_core_count'],2)
 def test_unknown_coreless_barrier(self):
  r=self.good(fixture('unknown-coreless'));a=r['by_mask_class']['forced']
  self.assertEqual(a['possible_run_count'],2);self.assertEqual(a['runs'][0]['segments'][0]['kind'],'coreless_possible');self.assertEqual(a['runs'][0]['end'],2);self.assertEqual(a['runs'][1]['start'],3);self.assertEqual(a['runs'][1]['segments'][0]['kind'],'leading_extension')
  self.assertEqual(r['complement']['unknown_seconds'],1)
 def test_empty(self):
  r=self.good(fixture('empty'));self.assertEqual(r['window_duration_seconds'],0);self.assertTrue(all(not x['runs'] and x['possible_seconds']==0 for x in r['by_mask_class'].values()))
 def test_independent_direct_q_partition(self):
  for name in ('bridge-tail','bridge-long','unknown-coreless','mask-barriers','empty'):
   req=fixture(name);r=self.good(req);q=req['transport_request']['ledger_request'];raw=call(Q,q['qualified_request']);self.assertEqual((raw.returncode,raw.stderr),(0,b''));self.assertEqual(hashlib.sha256(raw.stdout).hexdigest(),q['qualified_stdout_sha256']);original=json.loads(raw.stdout)
   for cl in ('forced','optional'):
    x=r['by_mask_class'][cl];g={i for z in original['by_range_status'][cl]['guaranteed_runs']['runs'] for i in range(z['start_offset_seconds'],z['end_offset_seconds'])};ps={i for z in original['by_range_status'][cl]['possible_envelope_runs']['runs'] for i in range(z['start_offset_seconds'],z['end_offset_seconds'])}
    core={i for z in x['runs'] for s in z['segments'] if s['kind']=='guaranteed_core' for i in range(s['start'],s['end'])};allpoints={i for z in x['runs'] for s in z['segments'] for i in range(s['start'],s['end'])};self.assertEqual(core,g);self.assertEqual(allpoints,ps)
    for z in x['runs']:
     for s in z['segments']:
      self.assertEqual(sum(k['duration_seconds'] for k in s['reporting_fragments']),s['end']-s['start'])
 def test_mask_class_missing_duplicate_barriers(self):
  r=self.good(fixture('mask-barriers'));forced=r['by_mask_class']['forced'];optional=r['by_mask_class']['optional']
  self.assertEqual([(z['start'],z['end']) for z in forced['runs']],[(0,1),(5,6)])
  self.assertEqual([(z['start'],z['end']) for z in optional['runs']],[(1,2),(3,4)])
  self.assertEqual(forced['possible_seconds']+optional['possible_seconds'],4)
  self.assertTrue(all(z['guaranteed_core_count']==1 for x in (forced,optional) for z in x['runs']))
 def test_refusals(self):
  q=fixture('bridge-tail');q['transport_stdout_sha256']='0'*64;self.bad(q)
  q=fixture('bridge-tail');q['transport_request']['ledger_stdout_sha256']='0'*64;self.bad(q)
  self.bad(b'{"transport_request":{},"transport_request":{}}');self.bad(b'\xff');self.bad(b' '*1065000)
 def test_dependency(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);cli.write_bytes(CLI.read_bytes());pins=json.loads((P/'SOURCE_PINS.json').read_bytes());self.assertEqual(len(pins),12)
   for x in pins:
    a=root/x['path'];a.parent.mkdir(parents=True,exist_ok=True);a.write_bytes((ROOT/x['path']).read_bytes())
   q=fixture('bridge-tail');self.assertEqual(call(cli,q).returncode,0)
   for x in pins:
    a=root/x['path'];b=a.read_bytes();mark=b'# inert local marker\n';a.write_bytes(mark+b' '*(len(b)-len(mark)));r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));a.write_bytes(b)
if __name__=='__main__':unittest.main()
