import copy,hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'sensitivity.py';Q=ROOT/'portable_lattice/l09/range-qualified-mask-runs/qualified_runs.py'
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=180)
def fixture(n):return json.loads((P/f'example-{n}.json').read_bytes())
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''),r.stderr);return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_PARTITION_SENSITIVITY"}\n'))
 def group(self,r):
  return next(x for x in r['groups'] if x['mask_class']=='forced' and x['run_mode']=='guaranteed_runs' and x['threshold_seconds']==3)
 def test_split(self):
  g=self.group(self.good(fixture('split')));self.assertEqual(g['original_qualifying_count'],1);self.assertEqual(g['all_fragment_transition'],{'neither':0,'before_only':1,'after_only':0,'both':0});self.assertEqual(g['before']['all']['qualifying_fragment_count'],1);self.assertEqual(g['after']['all']['qualifying_fragment_count'],0)
 def test_equal_totals_opposite(self):
  r=self.good(fixture('opposite'));g=self.group(r)
  self.assertEqual(g['original_qualifying_count'],2);self.assertEqual(g['before']['all']['qualifying_fragment_count'],g['after']['all']['qualifying_fragment_count']);self.assertEqual(g['before']['all']['qualifying_fragment_seconds'],4);self.assertEqual(g['after']['all']['qualifying_fragment_seconds'],4)
  self.assertEqual(g['all_fragment_transition'],{'neither':0,'before_only':1,'after_only':1,'both':0})
  self.assertEqual([(x['whole_start'],x['before']['all']['qualifying_fragment_count'],x['after']['all']['qualifying_fragment_count']) for x in g['runs']],[(0,0,1),(5,1,0)])
  self.assertEqual(r['before']['complement']['unknown_seconds'],1);self.assertEqual(r['after']['complement']['unknown_seconds'],1)
 def test_complement(self):
  g=self.group(self.good(fixture('complement')));z=g['runs'][0]['after']['complement'];self.assertEqual(z['fragment_count'],3);self.assertEqual(z['fragment_seconds'],3);self.assertEqual(z['whole_run_touched'],True);self.assertEqual(z['qualifying_fragment_count'],0)
 def test_empty(self):
  r=self.good(fixture('empty'));self.assertEqual(r['window_duration_seconds'],0);self.assertTrue(all(not g['runs'] for g in r['groups']));self.assertEqual(r['before']['complement']['unknown_seconds'],0)
 def test_direct_q_clip_oracle(self):
  for n in ('split','opposite','complement','empty'):
   req=fixture(n);r=self.good(req);q=req['before_ledger_request'];raw=call(Q,q['qualified_request']);self.assertEqual((raw.returncode,raw.stderr),(0,b''));self.assertEqual(hashlib.sha256(raw.stdout).hexdigest(),q['qualified_stdout_sha256']);orig=json.loads(raw.stdout)
   for g in r['groups']:
    src=orig['by_range_status'][g['mask_class']][g['run_mode']]['runs'];self.assertEqual(len(src),len(g['runs']))
    for i,(run,row) in enumerate(zip(src,g['runs'])):
     self.assertEqual((row['whole_run_ordinal'],row['whole_start'],row['whole_end']),(i,run['start_offset_seconds'],run['end_offset_seconds']))
     for side in ('before','after'):
      windows=req[side+'_ledger_request']['windows'];nsec=r['window_duration_seconds'];parts=[list(range(z['start'],z['end'])) for z in windows];rest=set(range(nsec))-set(t for z in parts for t in z);groups=[]
      for x in sorted(rest):
       if groups and groups[-1][-1]+1==x:groups[-1].append(x)
       else:groups.append([x])
      lengths=[len(set(z)&set(range(row['whole_start'],row['whole_end']))) for z in parts+groups];lengths=[k for k in lengths if k]
      v=row[side]['all'];self.assertEqual((v['fragment_count'],v['fragment_seconds'],v['qualifying_fragment_count'],v['qualifying_fragment_seconds']),(len(lengths),sum(lengths),sum(z>=g['threshold_seconds'] for z in lengths),sum(z for z in lengths if z>=g['threshold_seconds'])))
 def test_reversal_and_same_partition(self):
  q=fixture('opposite');r=self.group(self.good(q))
  z=dict(before_ledger_request=q['after_ledger_request'],before_stdout_sha256=q['after_stdout_sha256'],after_ledger_request=q['before_ledger_request'],after_stdout_sha256=q['before_stdout_sha256'])
  g=self.group(self.good(z));self.assertEqual(r['before'],g['after']);self.assertEqual(r['after'],g['before']);self.assertEqual(r['original_qualifying_count'],g['original_qualifying_count'])
  for s in ('all','windows','complement'):
   self.assertEqual({k:-v for k,v in r['delta'][s].items()},g['delta'][s])
  q['after_ledger_request']=q['before_ledger_request'];q['after_stdout_sha256']=q['before_stdout_sha256'];g=self.group(self.good(q));self.assertTrue(all(v==0 for x in g['delta'].values() for v in x.values()));self.assertEqual(g['all_fragment_transition']['before_only'],0);self.assertEqual(g['all_fragment_transition']['after_only'],0)
 def test_refusal(self):
  q=fixture('split');q['after_stdout_sha256']='0'*64;self.bad(q)
  q=fixture('split');q['after_ledger_request']['qualified_stdout_sha256']='0'*64;self.bad(q)
  q=fixture('split');q['after_ledger_request']['qualified_request']['masked_runs_request']['minimum_duration_seconds']=[1,4];self.bad(q)
  self.bad(b'{"before_ledger_request":{},"before_ledger_request":{}}');self.bad(b'\xff');self.bad(b' '*2110000)
 def test_dependency(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);cli.write_bytes(CLI.read_bytes())
   pins=json.loads((P/'SOURCE_PINS.json').read_bytes());self.assertEqual(len(pins),10)
   for x in pins:
    a=root/x['path'];a.parent.mkdir(parents=True,exist_ok=True);a.write_bytes((ROOT/x['path']).read_bytes())
   q=fixture('split');self.assertEqual(call(cli,q).returncode,0)
   for x in pins:
    a=root/x['path'];b=a.read_bytes();mark=b'# inert test marker\n';a.write_bytes(mark+b' '*(len(b)-len(mark)));r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));a.write_bytes(b)
if __name__=='__main__':unittest.main()
