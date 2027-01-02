import copy,hashlib,json,subprocess,sys,tempfile,unittest,importlib.util
from collections import Counter
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'evidence_progression.py';STATES=('accepted_verified','rejected_verified','within_window_unverified','undeclared_gap')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(x):return hashlib.sha256(x).hexdigest()
def load(s):return json.loads((P/(s+'.json')).read_bytes())
def cli(q,entry=ENTRY):return subprocess.run([sys.executable,'-I','-B',str(entry)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=320)
def dense(req):
 # Independent tiny byte classification, not interval sweep. Only synthetic supplied metadata.
 w=req['window_request'];a,b=w['expected_range']['start_offset'],w['expected_range']['end_offset_exclusive'];assert b-a<=64
 out={i:'undeclared_gap' for i in range(a,b)}
 for block in w['windows']:
  for p in block['seam_request']['partitions']:
   lo,hi=p['range']['start_offset'],p['range']['end_offset_exclusive']
   for i in range(lo,hi):
    out[i]='within_window_unverified'
    if p['disclosure'] is not None:
     for line in p['disclosure']['cover_request']['physical_request']['proof']['selected_lines']:
      if line['offset']<=i<line['offset']+line['length']:out[i]=line['status']+'_verified'
 return out
def good(name):
 q=load(name);r=cli(q);assert (r.returncode,r.stderr)==(0,b'');a=json.loads(r.stdout)
 assert a['request_sha256']==sha(canon(q)) and a['before_stdout_sha256']==q['before_stdout_sha256'] and a['after_stdout_sha256']==q['after_stdout_sha256']
 for t in (b'selected_raw_lines',b'base64',b'root_sha256',b'selected_lines',b'line_sha256'):assert t not in r.stdout
 x,y=dense(q['before_request']),dense(q['after_request'])
 for band,out in zip(q['before_request']['bands']+[None],a['bands']+[a['global_summary']]):
  coords=[i for i in x if band is None or band['start_offset']<=i<band['end_offset_exclusive']]
  m=Counter((x[i],y[i]) for i in coords);assert {(z['before_state'],z['after_state']):z['bytes'] for z in out['transitions']}=={(s,t):m[s,t] for s in STATES for t in STATES}
  for k,side in [(x,'before'),(y,'after')]:
   c=Counter(k[i] for i in coords);v=out[side];assert [v[s+'_bytes'] for s in STATES]==[c[s] for s in STATES]
   assert v['covered_bytes']==c[STATES[0]]+c[STATES[1]] and v['rejected_upper_bytes']==sum(c[s] for s in STATES[1:]) and v['rejected_lower_bytes']==c[STATES[1]]
  assert out['newly_verified_bytes']==sum(x[i] in STATES[2:] and y[i] in STATES[:2] for i in coords)
  assert out['no_longer_verified_bytes']==sum(x[i] in STATES[:2] and y[i] in STATES[2:] for i in coords)
 return a
class Tests(unittest.TestCase):
 def test_swapped_not_progression(self):
  r=good('swapped');g=r['global_summary'];self.assertEqual([g['before']['covered_bytes'],g['after']['covered_bytes'],g['newly_verified_bytes'],g['no_longer_verified_bytes']],[6,6,3,3]);self.assertEqual(g['verified_coordinate_relation'],'non_nested');self.assertEqual(g['conservative_rejection_interval_relation'],'non_nested_bounds')
 def test_new_rejected(self):
  r=good('nested-rejected');g=r['global_summary'];self.assertEqual((r['before_qualification'],r['after_qualification']),('withheld_unknown','violated_on_supplied_evidence'));self.assertEqual((g['before']['rejected_lower_bytes'],g['after']['rejected_lower_bytes'],g['conservative_rejection_interval_width_delta']),(0,3,-3));self.assertEqual(g['verified_coordinate_relation'],'strict_expansion')
 def test_new_accepted(self):
  r=good('nested-accepted');g=r['global_summary'];self.assertEqual((g['before']['rejected_upper_bytes'],g['after']['rejected_upper_bytes']),(6,3));self.assertEqual(g['conservative_rejection_interval_relation'],'strict_contraction')
 def test_gap_and_withheld(self):
  r=good('gap-withheld');g=r['global_summary'];self.assertEqual(g['verified_coordinate_relation'],'same_verified_coordinates');self.assertEqual((g['newly_verified_bytes'],g['no_longer_verified_bytes'],g['conservative_rejection_interval_width_delta']),(0,0,0));self.assertEqual(next(z['bytes'] for z in g['transitions'] if z['before_state']=='undeclared_gap' and z['after_state']=='within_window_unverified'),3)
 def test_partial_and_same(self):
  r=good('partial-loss');g=r['global_summary'];self.assertEqual(g['no_longer_verified_bytes'],2);self.assertEqual(g['verified_coordinate_relation'],'strict_contraction');self.assertEqual(g['conservative_rejection_interval_relation'],'strict_expansion')
  r=good('same');self.assertEqual(r['global_summary']['verified_coordinate_relation'],'same_verified_coordinates');self.assertEqual(r['global_summary']['conservative_rejection_interval_relation'],'same_bounds')
 def test_refusals(self):
  q=load('swapped')
  for f in (lambda z:z.update(before_stdout_sha256='0'*64),lambda z:z['after_request']['window_request'].update(expected_root='0'*64),lambda z:z['after_request']['window_request']['expected_range'].update(start_offset=1),lambda z:z['after_request']['bands'][0].update(max_rejected_bytes=1)):
   x=copy.deepcopy(q);f(x);r=cli(x);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_EVIDENCE_PROGRESSION"}\n'))
  for raw in (b'{"x":1,"x":2}',b'{"x":1.0}',b'\xff'):
   r=cli(raw);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_contradiction_guard(self):
  # Impossible under valid same-root verified proofs; test defensive arithmetic boundary only.
  spec=importlib.util.spec_from_file_location('reviewed_progression',ENTRY);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  with self.assertRaises(ValueError):m.matrix(([(0,1)],[(0,1,'accepted_verified')]), ([(0,1)],[(0,1,'rejected_verified')]),0,1)
 def test_all_pins(self):
  q=load('swapped');pins=json.loads((P/'SOURCE_PINS.json').read_text())
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);e=root/ENTRY.relative_to(ROOT);e.parent.mkdir(parents=True);e.write_bytes(ENTRY.read_bytes());marker=root/'marker'
   for x in pins:
    p=root/x['path'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/x['path']).read_bytes())
   original=cli(q,e);self.assertEqual((original.returncode,original.stderr),(0,b''))
   for x in pins:
    p=root/x['path'];b=p.read_bytes();c=('open('+repr(str(marker))+').close()\n').encode();p.write_bytes(c+b' '*(len(b)-len(c)));r=cli(q,e);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());p.unlink();r=cli(q,e);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));p.write_bytes(b)
if __name__=='__main__':unittest.main()
