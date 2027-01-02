import copy,hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'compile_handoff.py';R=ROOT/'portable_lattice/l07/parallel-reference-declared-path-handoff/path_handoff.py'
CELLS=('c0p0','c0p1','c1p0','c1p1')
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def load(n):return json.loads((P/(n+'.json')).read_bytes())
def call(q,entry=ENTRY):return subprocess.run([sys.executable,'-I','-B',str(entry)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=300)
def good(q):
 z=call(q);assert (z.returncode,z.stderr)==(0,b'');a=json.loads(z.stdout);assert a['request_sha256']==sha(cj(q)) and a['externally_shared'] is False and a['route_selected'] is False and a['actual_action_performed'] is False
 led=a['stage_ledger'];r=a['verified_handoff'];assert led['compiled_handoff_request_sha256']==r['request_sha256'] and led['compiled_handoff_stdout_sha256']==sha(cj(r)+b'\n') and led['reference_change_stdout_sha256']==r['reference_change_stdout_sha256']
 assert [x['graph_stdout_sha256'] for x in led['cells']]==[x['graph_stdout_sha256'] for x in r['cells']]
 if q.get('emit_compiled_envelope',False):
  assert a['compiled_envelope_emitted'] is True and a['compiled_envelope_contains_caller_literal_data_not_sanitized'] is True
  x=a['compiled_reference_handoff'];assert sha(cj(x['request']))==led['compiled_handoff_request_sha256'] and x['stdout_sha256']==led['compiled_handoff_stdout_sha256']
  for name,l in zip(CELLS,led['cells']):
   p=x['request']['reference_change']['request']['cells'][name];g=x['request']['graph_cells'][name]
   assert l['parallel_request_sha256']==sha(cj(p['request'])) and l['parallel_stdout_sha256']==p['stdout_sha256']
   assert l['graph_request_sha256']==sha(cj(g['request'])) and l['graph_stdout_sha256']==g['stdout_sha256'] and l['dag_receipt_sha256_excluding_lf']==g['request']['graph_receipt_sha256']
   for i,f in enumerate(l['fk_receipts']):
    assert f['stdout_sha256_including_lf']==p['request']['relationships'][i]['stdout_sha256'] and f['receipt_sha256_excluding_lf']==g['request']['relationships'][i]['receipt_sha256'] and f['stdout_sha256_including_lf']!=f['receipt_sha256_excluding_lf']
 else:
  assert a['compiled_reference_handoff'] is None and a['compiled_envelope_emitted'] is False and a['compiled_envelope_contains_caller_literal_data_not_sanitized'] is False
  assert not any(x in z.stdout for x in (b'source-a',b'parent-b',b'target-c',b'join-step',b'parent_keys',b'child_keys',b'dataset_rows'))
 return a
class Tests(unittest.TestCase):
 def test_manual_exact_parity(self):
  a=good(load('cross-permissive'));x=a['compiled_reference_handoff'];self.assertEqual(sha(cj(x['request'])),'d91614bcaa6b6a08a2737771cae9caf8d1a5318bf9f76c2010ed2f5dd8f5a2c2');self.assertEqual(x['stdout_sha256'],'0651a56f4ae3d7c335a904832f0195a5ed21980a89453d847100063d79abcffd')
  z=call(x['request'],R);self.assertEqual((z.returncode,z.stderr),(0,b''));self.assertEqual(sha(z.stdout),x['stdout_sha256'])
  r=a['verified_handoff']['cells'];self.assertEqual([x['relational_qualification'] for x in r],['satisfied_on_supplied_budget']*4);self.assertEqual([x['path_counts']['failure_only'] for x in r],['0','1','1','0'])
 def test_false_default(self):
  q=load('default-private');a=good(q);q['emit_compiled_envelope']=False;b=good(q);self.assertEqual(a['verified_handoff'],b['verified_handoff']);self.assertEqual(a['stage_ledger'],b['stage_ledger']);self.assertNotEqual(a['request_sha256'],b['request_sha256'])
 def test_typed_and_empty(self):
  a=good(load('typed'));self.assertTrue(all(x['relationships'][0]['strict_path_check_status']=='checked_pass' for x in a['verified_handoff']['cells']))
  b=good(load('empty'));self.assertTrue(all(x['path_counts']['unreviewed_only']=='2' for x in b['verified_handoff']['cells']))
 def test_unmapped_literal_digest(self):
  q=load('cross-permissive');q['graph']['datasets'].append(dict(dataset_id='isolated-literal',kind='external',sha256='a'*64));a=good(q);g=a['compiled_reference_handoff']['request']['graph_cells']
  for c in g.values():
   x=next(z for z in c['request']['graph']['datasets'] if z['dataset_id']=='isolated-literal');self.assertEqual(x['sha256'],'a'*64);self.assertNotIn('isolated-literal',[z['dataset_id'] for z in c['request']['dataset_rows']])
  self.assertTrue(all(x['declared_path_count']=='2' for x in a['verified_handoff']['cells']))
 def test_four_composite_parents(self):
  ids=['source-a','parent-b','parent-c','parent-d'];child='target-e';a,b=[False,0],[-0.0,0.0]
  def children(values):return [dict((k,v) for i in range(4) for k,v in ((f'x{i}',x),(f't{i}',f'synthetic-tag{i}'))) for x in values]
  def parents(values):return [[dict(pk=x,tag=f'synthetic-tag{i}') for x in values] for i in range(4)]
  rels=[dict(parent_keys=['pk','tag'],child_keys=[f'x{i}',f't{i}'],absent_policy='allowed',null_policy='withheld',max_violating_rows=2,max_withheld_rows=2,transition=dict(parent_dataset_id=k,step_id='join',child_dataset_id=child)) for i,k in enumerate(ids)]
  graph=dict(datasets=[dict(dataset_id=k,kind='external' if k==ids[0] else 'generated',sha256=None) for k in ids+[child]],steps=[dict(step_id='unchecked',inputs=[ids[0]],outputs=ids[1:]),dict(step_id='join',inputs=ids,outputs=[child])],source_dataset_id=ids[0],target_dataset_id=child)
  q=dict(children=dict(before=children(a),after=children(b)),parent_snapshots=dict(before=parents(a),after=parents(b)),relations=rels,row_pairs=[[0,0],[1,1]],global_limits=dict(max_any_violating_rows=2,max_any_withheld_rows=2),graph=graph,emit_compiled_envelope=True);r=good(q)
  for i,z in enumerate(r['verified_handoff']['cells']):
   self.assertEqual(len(z['relationships']),4);self.assertEqual(z['declared_path_count'],'4');self.assertEqual(z['unchecked_transition_count'],3);self.assertEqual(z['relational_qualification'],'satisfied_on_supplied_budget');self.assertEqual(z['path_counts'],dict(all_checked_pass='1',failure_only='0',unreviewed_only='3',failure_and_unreviewed='0') if i in (0,3) else dict(all_checked_pass='0',failure_only='1',unreviewed_only='0',failure_and_unreviewed='3'))
 def test_malformed_and_invalid_graph(self):
  q=load('cross-permissive')
  for f in (lambda z:z['graph']['datasets'][0].update(sha256='a'*64),lambda z:z['graph']['datasets'].append(dict(dataset_id='isolated',kind='external',sha256=None)),lambda z:z['parent_snapshots']['before'].pop(),lambda z:z['relations'][1].update(transition=z['relations'][0]['transition']),lambda z:z['row_pairs'].__setitem__(0,[True,0]),lambda z:z.update(emit_compiled_envelope='yes'),lambda z:z['graph']['steps'].append(dict(step_id='other-producer',inputs=['source-a'],outputs=['target-c'])),lambda z:z['relations'][0]['transition'].update(step_id='not-declared')):
   x=copy.deepcopy(q);f(x);r=call(x);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_REFERENCE_COMPILER"}\n'))
  for b in (b'{"x":1,"x":2}',b'{"x":NaN}',b'\xff'):
   r=call(b);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_no_raw_default_duplicate_and_absent(self):
  for n in ('unused-duplicate','allowed-absent'):
   r=good(load(n))['verified_handoff']['cells'][3];self.assertEqual(r['relational_qualification'],'satisfied_on_supplied_budget');self.assertEqual(r['relationships'][0]['strict_path_check_status'],'checked_fail')
 def test_pins(self):
  q=load('default-private');pins=json.loads((P/'SOURCE_PINS.json').read_text())
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);e=root/ENTRY.relative_to(ROOT);e.parent.mkdir(parents=True);e.write_bytes(ENTRY.read_bytes());marker=root/'marker'
   for x in pins:
    p=root/x['path'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/x['path']).read_bytes())
   self.assertEqual(call(q,e).returncode,0)
   for x in pins:
    p=root/x['path'];b=p.read_bytes();c=('open('+repr(str(marker))+').close()\n').encode();p.write_bytes(c+b' '*(len(b)-len(c)));r=call(q,e);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());p.unlink();r=call(q,e);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));p.write_bytes(b)
if __name__=='__main__':unittest.main()
