from pathlib import Path
from collections import Counter
import base64,datetime,hashlib,itertools,json,shutil,subprocess,sys,tempfile,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'transport.py'
C=ROOT/'portable_lattice/l09/window-qualified-mask-ledger/window_ledger.py'
T=ROOT/'portable_lattice/l14/inert_table.py'
CLASSES=('forced','optional','duplicate','missing')
STATUS=('guaranteed_overload','possible_only_overload','no_overload_possible','unknown')
HEAD=['band_kind','band_ordinal','band_half_open_spans','band_duration_seconds','mask_class','envelope_status','duration_seconds','declared_demand_unit_time','declared_demand_unit','duration_unit']
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def load(name):return json.loads((P/(name+'.json')).read_bytes())
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=180)
def sec(a,b):return int((datetime.datetime.fromisoformat(a.replace('Z','+00:00'))-datetime.datetime.fromisoformat(b.replace('Z','+00:00'))).total_seconds())
def dense(q):
 rq=q['ledger_request'];b=rq['qualified_request'];r=b['reconciliation_request']['range_request'];h=b['masked_runs_request']['alignment_request'];grid=h['grid']['request'];env=h['envelope']['request'];n=env['window'][1];step=grid['step_seconds']
 points=list(range(0,n,step));edges=[[i for i,v in enumerate(points) if sec(x['earliest'],grid['start'])<=v<sec(x['end_exclusive'],grid['start'])] for x in r['observations']]
 possibilities=[]
 for assignment in itertools.product(*[[None]+e for e in edges]):
  used=[x for x in assignment if x is not None]
  if len(used)==len(set(used)):possibilities.append(set(used))
 best=max(map(len,possibilities));sets=[x for x in possibilities if len(x)==best];counts=Counter(sec(t,grid['start']) for t in grid['observations'])
 result={}
 for a in range(n):
  j=a//step;v=points[j];count=counts[v];cl='missing' if count==0 else 'duplicate' if count>1 else 'forced' if all(j in k for k in sets) else 'optional'
  load=sum(x['weight'] for x in env['intervals'] if x['start']<=a<x['end'])
  cap=next((x for x in env['schedule'] if x['start']<=a<x['end']),None)
  stat='unknown' if cap is None else STATUS[0] if load>cap['max_capacity'] else STATUS[1] if load>cap['min_capacity'] else STATUS[2]
  label=next((i for i,x in enumerate(rq['windows']) if x['start']<=a<x['end']),-1)
  duration,demand=result.get((label,cl,stat),(0,0));result[label,cl,stat]=(duration+1,demand+load)
 return result
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''),r.stderr);return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def decoded(self,r):
  z=r['inert_table'];out=call(T,dict(operation='decode',transport=z['transport'],manifest=z['manifest']))
  self.assertEqual((out.returncode,out.stderr),(0,b''));self.assertEqual(sha(canon(json.loads(out.stdout))),z['manifest']['table_sha256'])
  # Also decode simple inert tokens independently, exactly preserving scalar types.
  vals=[[json.loads(base64.urlsafe_b64decode(t[4:]+'='*(-len(t[4:])%4))) for t in x.split(',')] for x in z['transport'].splitlines()]
  self.assertEqual(json.loads(out.stdout),dict(headers=vals[0],rows=vals[1:]));self.assertEqual(vals[0],HEAD);return vals[1:]
 def check_dense(self,name):
  q=load(name);r=self.good(q);rows=self.decoded(r);oracle=dense(q);bands=len(q['ledger_request']['windows'])
  self.assertEqual(len(rows),(bands+1)*16);self.assertEqual(len({(v[1],v[4],v[5]) for v in rows}),len(rows))
  for v in rows:
   self.assertEqual((v[6],v[7]),(oracle.get((v[1],v[4],v[5]),(0,0))[0],str(oracle.get((v[1],v[4],v[5]),(0,0))[1])))
   self.assertIs(type(v[6]),int);self.assertIs(type(v[7]),str);self.assertEqual(v[9],'seconds')
  self.assertEqual(sum(x[6] for x in rows),r['conservation']['duration_seconds'])
  self.assertEqual(sum(int(x[7]) for x in rows),int(r['conservation']['declared_demand_unit_time']))
  return r,rows
 def test_unknown_mixed(self):self.check_dense('example-unknown')
 def test_complement_geometry(self):
  _,rows=self.check_dense('example-complement');self.assertEqual({x[2] for x in rows if x[0]=='complement'},{'[[0,1],[2,3],[4,5]]'})
 def test_empty_band_explicit(self):
  r,rows=self.check_dense('example-empty');self.assertEqual(len(rows),16);self.assertTrue(all(x[2]=='[]' and x[6]==0 and x[7]=='0' for x in rows));self.assertEqual(r['conservation']['duration_seconds'],0)
 def test_equal_totals_distinct_unknown_missing(self):
  a,ar=self.check_dense('control-unknown');b,br=self.check_dense('control-missing')
  self.assertEqual(a['conservation']['duration_seconds'],b['conservation']['duration_seconds']);self.assertEqual(a['conservation']['declared_demand_unit_time'],b['conservation']['declared_demand_unit_time'])
  self.assertNotEqual(a['inert_table']['manifest']['table_sha256'],b['inert_table']['manifest']['table_sha256'])
  self.assertEqual(sum(x[6] for x in ar if x[5]=='unknown'),2);self.assertEqual(sum(x[6] for x in br if x[5]=='unknown'),0)
  self.assertEqual(sum(x[6] for x in ar if x[1]==0 and x[4]=='missing'),0);self.assertEqual(sum(x[6] for x in br if x[1]==0 and x[4]=='missing'),2)
 def test_large_decimal_exact(self):
  r=self.good(load('example-large'));rows=self.decoded(r);n=64*31622400;mass=n*((1<<31)-1)
  self.assertGreater(mass,2**53);self.assertEqual(r['conservation']['declared_demand_unit_time'],str(mass));self.assertEqual(sum(int(x[7]) for x in rows),mass)
  self.assertEqual({x[8] for x in rows},{'synthetic unités'});self.assertTrue(any(int(x[7])>2**53 for x in rows))
 def test_stale_and_malformed(self):
  q=load('example-unknown');q['ledger_stdout_sha256']='0'*64;self.bad(q)
  q=load('example-unknown');q['ledger_request']['windows']=[{'start':0,'end':1}]*9;self.bad(q)
  self.bad(b'{"ledger_request":{},"ledger_request":{}}');self.bad(b'\xff');self.bad(b' '*1060000)
 def test_all_literal_sources_gate(self):
  q=load('example-unknown')
  # Fixed exact source closure; never enumerate unrelated joined lanes.
  deps=[ROOT/x for x in (
   'portable_lattice/l03/grid_coverage.py',
   'portable_lattice/l03/range-point-reconciliation/reconcile.py',
   'portable_lattice/l03/uncertain-grid/uncertain_grid.py',
   'portable_lattice/l03/verified-grid-entry/verified_entry.py',
   'portable_lattice/l09/capacity-envelope/envelope.py',
   'portable_lattice/l09/grid-envelope-alignment/grid_envelope_alignment.py',
   'portable_lattice/l09/interval_ledger.py',
   'portable_lattice/l09/masked-envelope-runs/masked_runs.py',
   'portable_lattice/l09/range-qualified-mask-runs/qualified_runs.py',
   'portable_lattice/l09/window-qualified-mask-ledger/window_ledger.py',
   'portable_lattice/l14/inert_table.py')]
  self.assertEqual(len(deps),11);self.assertEqual(len(set(deps)),11)
  self.assertEqual(set(str(x.relative_to(ROOT)) for x in deps),{x['path'] for x in json.loads((P/'SOURCE_PINS.json').read_bytes())})
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for p in deps:
    a=root/p.relative_to(ROOT);a.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,a)
   unrelated=root/'portable_lattice/unrelated_fixture_only/ignored.py';unrelated.parent.mkdir(parents=True)
   unrelated.write_bytes(b'# harmless unrelated module; not a dependency\n')
   valid=call(cli,q);self.assertEqual((valid.returncode,valid.stderr),(0,b''));self.assertEqual(json.loads(valid.stdout),self.good(q))
   self.assertEqual(unrelated.read_bytes(),b'# harmless unrelated module; not a dependency\n')
   for p in deps:
    a=root/p.relative_to(ROOT);b=a.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';a.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));a.unlink()
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));a.write_bytes(b)
if __name__=='__main__':unittest.main()
