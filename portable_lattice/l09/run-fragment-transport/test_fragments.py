import base64,copy,hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
P=Path(__file__).resolve().parent; ROOT=P.parents[2]; CLI=P/'run_transport.py'; L14=ROOT/'portable_lattice/l14/inert_table.py'
def cj(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(x):return hashlib.sha256(x).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=180)
def fixture(name):return json.loads((P/f'example-{name}.json').read_bytes())
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q); self.assertEqual((r.returncode,r.stderr),(0,b''),r.stderr);return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_RUN_TRANSPORT"}\n'))
 def tables(self,r):
  out={}
  for k,v in r['tables'].items():
   z=v['inert_table'];dec=call(L14,dict(operation='decode',**z))
   self.assertEqual((dec.returncode,dec.stderr),(0,b''));self.assertEqual(sha(dec.stdout),v['decode_stdout_sha256'])
   cells=[[json.loads(base64.urlsafe_b64decode(t[4:]+'='*(-len(t[4:])%4))) for t in s.split(',')] for s in z['transport'].splitlines()]
   self.assertEqual(json.loads(dec.stdout),dict(headers=cells[0],rows=cells[1:]))
   out[k]=[dict(zip(cells[0],row)) for row in cells[1:]]
  return out
 def test_split_nonadditive(self):
  t=self.tables(self.good(fixture('split')))
  f=[x for x in t['fragments'] if x['mask_class']=='forced' and x['run_mode']=='guaranteed_runs']
  self.assertEqual([(x['whole_start'],x['whole_end'],x['fragment_start'],x['fragment_end']) for x in f],[(0,4,0,2),(0,4,2,4)])
  b=[x for x in t['band_thresholds'] if x['mask_class']=='forced' and x['run_mode']=='guaranteed_runs' and x['threshold_seconds']==3 and x['band_kind']=='window']
  self.assertEqual([(x['qualifying_fragment_count'],x['qualifying_whole_runs_touching']) for x in b],[(0,1),(0,1)])
  g=[x for x in t['global_thresholds'] if x['mask_class']=='forced' and x['run_mode']=='guaranteed_runs' and x['threshold_seconds']==3]
  self.assertEqual([(x['original_run_count'],x['qualifying_original_run_count'],x['qualifying_original_seconds']) for x in g],[(1,1,4)])
 def test_complement_distinct_touch(self):
  t=self.tables(self.good(fixture('complement')))
  f=[x for x in t['fragments'] if x['mask_class']=='forced' and x['run_mode']=='guaranteed_runs' and x['band_kind']=='complement']
  self.assertEqual([(x['fragment_start'],x['fragment_end'],x['whole_run_ordinal']) for x in f],[(0,1,0),(2,3,0),(4,5,0)])
  b=[x for x in t['band_thresholds'] if x['mask_class']=='forced' and x['run_mode']=='guaranteed_runs' and x['threshold_seconds']==1 and x['band_kind']=='complement']
  self.assertEqual([(x['fragment_count'],x['distinct_whole_runs_touching']) for x in b],[(3,1)])
 def test_empty_explicit(self):
  t=self.tables(self.good(fixture('empty')));self.assertEqual(t['fragments'],[])
  self.assertTrue(t['band_thresholds']);self.assertTrue(all(x['band_kind']=='complement' and x['known_seconds']==0 and x['unknown_seconds']==0 and x['fraction_denominator'] is None for x in t['band_thresholds']))
  self.assertTrue(all(x['original_run_count']==0 for x in t['global_thresholds']))
 def test_unknown_and_zero(self):
  t=self.tables(self.good(fixture('unknown')))
  self.assertTrue(any(x['unknown_seconds']>0 for x in t['band_thresholds']))
  self.assertTrue(all(x['total_fragment_seconds']<=x['known_seconds'] for x in t['band_thresholds']))
  self.assertTrue(all((x['fraction_denominator'] is None)==(x['known_seconds']==0) for x in t['band_thresholds']))
 def test_exact_independent_fragment_oracle(self):
  for n in ('split','complement','unknown','empty'):
   q=fixture(n);r=self.good(q);t=self.tables(r);w=q['ledger_request']['windows'];d=r['window_duration_seconds']
   band=[('window',i,[(v['start'],v['end'])]) for i,v in enumerate(w)]
   complement=[];pos=0
   for v in w:
    if pos<v['start']:complement.append((pos,v['start']))
    pos=v['end']
   if pos<d:complement.append((pos,d))
   band.append(('complement',-1,complement))
   allrows=t['fragments'];original={}
   for x in allrows:
    k=(x['mask_class'],x['run_mode'],x['whole_run_ordinal']);v=(x['whole_start'],x['whole_end'])
    self.assertTrue(k not in original or original[k]==v);original[k]=v
   expected={(kind,i,j,*k,max(a,l),min(b,u)) for kind,i,sp in band for j,(a,b) in enumerate(sp) for k,(l,u) in original.items() if max(a,l)<min(b,u)}
   actual={(x['band_kind'],x['band_ordinal'],x['span_ordinal'],x['mask_class'],x['run_mode'],x['whole_run_ordinal'],x['fragment_start'],x['fragment_end']) for x in allrows}
   self.assertEqual(expected,actual);self.assertEqual(len(actual),len(allrows))
 def test_original_q_exact_oracle(self):
  Q=ROOT/'portable_lattice/l09/range-qualified-mask-runs/qualified_runs.py'
  for n in ('split','complement','unknown','empty'):
   q=fixture(n);req=q['ledger_request'];raw=call(Q,req['qualified_request'])
   self.assertEqual((raw.returncode,raw.stderr),(0,b''));self.assertEqual(sha(raw.stdout),req['qualified_stdout_sha256'])
   orig=json.loads(raw.stdout);t=self.tables(self.good(q));f=t['fragments']
   expected={(cl,mode,j):(x['start_offset_seconds'],x['end_offset_seconds']) for cl in ('forced','optional') for mode in ('guaranteed_runs','possible_envelope_runs') for j,x in enumerate(orig['by_range_status'][cl][mode]['runs'])}
   self.assertEqual({(x['mask_class'],x['run_mode'],x['whole_run_ordinal']):(x['whole_start'],x['whole_end']) for x in f},expected)
   for k,(a,b) in expected.items():
    pieces=sorted((x['fragment_start'],x['fragment_end']) for x in f if (x['mask_class'],x['run_mode'],x['whole_run_ordinal'])==k)
    self.assertEqual(pieces[0][0],a);self.assertEqual(pieces[-1][1],b);self.assertTrue(all(l[1]==r[0] for l,r in zip(pieces,pieces[1:])))
   for x in t['global_thresholds']:
    runs=[(a,b) for k,(a,b) in expected.items() if k[:2]==(x['mask_class'],x['run_mode'])]
    tmin=x['threshold_seconds'];self.assertEqual(x['original_run_count'],len(runs));self.assertEqual(x['qualifying_original_run_count'],sum(b-a>=tmin for a,b in runs));self.assertEqual(x['qualifying_original_seconds'],sum(b-a for a,b in runs if b-a>=tmin))
 def test_refusals(self):
  q=fixture('split');q['ledger_stdout_sha256']='0'*64;self.bad(q)
  self.bad(b'{"ledger_request":{},"ledger_request":{}}');self.bad(b'\xff');self.bad(b' '*1060000)
 def test_literal_dependency_gate(self):
  q=fixture('split');pins=json.loads((P/'SOURCE_PINS.json').read_bytes());self.assertEqual(len(pins),11)
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);cli.write_bytes(CLI.read_bytes())
   for x in pins:
    a=root/x['path'];a.parent.mkdir(parents=True,exist_ok=True);a.write_bytes((ROOT/x['path']).read_bytes())
   self.assertEqual(call(cli,q).returncode,0)
   for x in pins:
    a=root/x['path'];b=a.read_bytes();marker=b'# inert marker must not be activated\n';a.write_bytes(marker+b' '*(len(b)-len(marker)));r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));a.write_bytes(b)
if __name__=='__main__':unittest.main()
