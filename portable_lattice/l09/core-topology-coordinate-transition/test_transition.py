import hashlib,json,subprocess,sys,tempfile,unittest,collections,itertools
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'transition.py'
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=240)
def fixture(n):return json.loads((P/f'example-{n}.json').read_bytes())
def m(r):return {(x['mask_class'],x['before_role'],x['after_role']):x['duration_seconds'] for x in r['transitions']}
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''),r.stderr);return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_TOPOLOGY_TRANSITION"}\n'))
 def test_equal_marginals_bridge_shift(self):
  r=self.good(fixture('role-shift'));g=r['global'];d=m(g);self.assertEqual(g['before_role_seconds'],g['after_role_seconds']);self.assertEqual(d['forced','guaranteed_core','interior_bridge'],1);self.assertEqual(d['forced','interior_bridge','guaranteed_core'],1)
  self.assertEqual([(x['start'],x['end']) for x in r['changed_regions']],[(2,3),(3,4)])
 def test_unknown_shift(self):
  r=self.good(fixture('unknown-shift'));d=m(r['global']);self.assertEqual(d['forced','unknown','coreless_possible'],1);self.assertEqual(d['forced','coreless_possible','unknown'],1)
  self.assertEqual(r['global']['before_role_seconds'],r['global']['after_role_seconds'])
 def test_nonmask_distinct(self):
  r=self.good(fixture('nonmask'));d=m(r['global']);self.assertEqual(d['missing','nonmask_unknown','nonmask_known'],1);self.assertEqual(d['duplicate','nonmask_known','nonmask_unknown'],1)
  self.assertEqual(sum(x['duration_seconds'] for x in r['global']['transitions']),6)
 def test_empty(self):
  r=self.good(fixture('empty'));self.assertEqual(r['window_duration_seconds'],0);self.assertEqual(r['global']['transitions'],[]);self.assertEqual(r['changed_regions'],[])
 def test_scope_partition_conservation(self):
  for n in ('role-shift','unknown-shift','nonmask','empty'):
   r=self.good(fixture(n));counts={};total=0
   for band in r['windows']+[r['complement']]:
    self.assertEqual(sum(x['duration_seconds'] for x in band['transitions']),band['duration_seconds'])
    for k,v in m(band).items():counts[k]=counts.get(k,0)+v
    total+=band['duration_seconds']
   self.assertEqual(counts,m(r['global']));self.assertEqual(total,r['window_duration_seconds'])
 def test_dense_independent_role_oracle(self):
  classes={'role-shift':['forced']*6,'unknown-shift':['forced']*4,'nonmask':['forced','optional','missing','optional','duplicate','forced'],'empty':[]}
  def oracle(req,cls):
   c=req['transport_request']['ledger_request']['qualified_request']['masked_runs_request']['alignment_request']['envelope']['request']
   codes=[]
   for t,k in enumerate(cls):
    x=next((x for x in c['schedule'] if x['start']<=t<x['end']),None);d=sum(x['weight'] for x in c['intervals'] if x['start']<=t<x['end'])
    z=('nonmask_known' if x else 'nonmask_unknown') if k in ('missing','duplicate') else 'unknown' if x is None else 'G' if d>x['max_capacity'] else 'P' if d>x['min_capacity'] else 'known_nonoverload'
    codes.append(z)
   result=list(codes)
   for key,group in itertools.groupby(range(len(cls)),key=lambda t:(cls[t],codes[t] in ('G','P'))):
    run=list(group)
    if not key[1]:continue
    core=[t for t in run if codes[t]=='G']
    for t in run:result[t]='guaranteed_core' if codes[t]=='G' else 'coreless_possible' if not core else 'leading_extension' if t<min(core) else 'trailing_extension' if t>max(core) else 'interior_bridge'
   return result
  for name,cls in classes.items():
   q=fixture(name);r=self.good(q);b=oracle(q['before_topology_request'],cls);a=oracle(q['after_topology_request'],cls)
   self.assertEqual(m(r['global']),dict(collections.Counter(zip(cls,b,a))))
   for band in r['windows']+[r['complement']]:
    cells=[t for z in band['spans'] for t in range(z['start'],z['end'])]
    self.assertEqual(m(band),dict(collections.Counter((cls[t],b[t],a[t]) for t in cells)))
 def test_refusal(self):
  q=fixture('role-shift');q['after_stdout_sha256']='0'*64;self.bad(q)
  q=fixture('role-shift');q['after_topology_request']['transport_request']['ledger_request']['windows']=[dict(start=0,end=6)];self.bad(q)
  q=fixture('role-shift');q['after_topology_request']['transport_request']['ledger_request']['qualified_request']['masked_runs_request']['alignment_request']['envelope']['request']['intervals'][0]['weight']=3;self.bad(q)
  self.bad(b'{"before_topology_request":{},"before_topology_request":{}}');self.bad(b'\xff');self.bad(b' '*2130000)
 def test_dependency(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);cli.write_bytes(CLI.read_bytes());pins=json.loads((P/'SOURCE_PINS.json').read_bytes());self.assertEqual(len(pins),13)
   for x in pins:
    a=root/x['path'];a.parent.mkdir(parents=True,exist_ok=True);a.write_bytes((ROOT/x['path']).read_bytes())
   q=fixture('role-shift');self.assertEqual(call(cli,q).returncode,0)
   for x in pins:
    a=root/x['path'];b=a.read_bytes();mark=b'# inert local marker\n';a.write_bytes(mark+b' '*(len(b)-len(mark)));r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));a.write_bytes(b)
if __name__=='__main__':unittest.main()
