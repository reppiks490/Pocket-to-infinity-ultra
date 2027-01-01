import collections,copy,hashlib,json,math,subprocess,sys,tempfile,unittest
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'path_handoff.py';G=ROOT/'portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py';DAG=ROOT/'portable_lattice/l17/provenance_dag.py'
CELLS=('c0p0','c0p1','c1p0','c1p1');MASKS=('all_checked_pass','failure_only','unreviewed_only','failure_and_unreviewed')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def load(n):return json.loads((P/(n+'.json')).read_bytes())
def call(q,entry=ENTRY):return subprocess.run([sys.executable,'-I','-B',str(entry)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=240)
def equal(x,y):return type(x)is type(y) and x==y and (type(x)is not float or x!=0 or math.copysign(1,x)==math.copysign(1,y))
def key_equal(a,b,ak,bk):return all(k in a and j in b and a[k] is not None and b[j] is not None and equal(a[k],b[j]) for k,j in zip(ak,bk))
def oracle(p,g,mapping):
 states={};details=[]
 for i,(r,z) in enumerate(zip(p['relationships'],mapping)):
  ps=r['parents'];cs=p['children'];pk=r['parent_keys'];ck=r['child_keys'];unique=sum(sum(key_equal(a,b,pk,pk) for b in ps)==1 for a in ps);valid=sum(sum(key_equal(a,b,ck,pk) for b in ps)==1 for a in cs)
  status=1 if unique!=len(ps) or valid!=len(cs) else 2 if not cs else 0
  t=tuple(z[k] for k in ('parent_dataset_id','step_id','child_dataset_id'));states[t]=status;details.append((unique,valid,('checked_pass','checked_fail','unreviewed')[status]))
 # Independent bounded DFS through these small synthetic declared graphs; no runtime use.
 adj=collections.defaultdict(list)
 for step in g['graph']['steps']:
  for a in step['inputs']:
   for b in step['outputs']:adj[a].append((a,step['step_id'],b))
 paths=collections.Counter()
 def dfs(x,s):
  if x==g['target_dataset_id']:paths[s]+=1;return
  for z in adj[x]:dfs(z[2],s|states.get(z,2))
 dfs(g['source_dataset_id'],0);return {k:str(paths[i]) for i,k in enumerate(MASKS)},details
def good(n):
 q=load(n);r=call(q);assert (r.returncode,r.stderr)==(0,b'');a=json.loads(r.stdout)
 assert a['request_sha256']==sha(canon(q)) and a['reference_change_stdout_sha256']==q['reference_change']['stdout_sha256']
 assert not any(x in r.stdout for x in (b'source-a',b'parent-b',b'target-c',b'join-step',b'unchecked-upstream',b'parent_keys',b'child_keys',b'dataset_rows'))
 for k,z in zip(CELLS,a['cells']):
  counts,details=oracle(q['reference_change']['request']['cells'][k]['request'],q['graph_cells'][k]['request'],q['relation_mapping']);assert z['path_counts']==counts and z['graph_stdout_sha256']==q['graph_cells'][k]['stdout_sha256'];assert z['unchecked_transition_count']==1
  assert [(a['parent_unique_count'],a['child_valid_count'],a['strict_path_check_status']) for a in z['relationships']]==details
 return a
class Tests(unittest.TestCase):
 def test_permissive_cross_strict_fail(self):
  r=good('cross-permissive')['cells'];self.assertEqual([x['relational_qualification'] for x in r],['satisfied_on_supplied_budget']*4);self.assertEqual([x['path_counts'] for x in r],[dict(all_checked_pass='1',failure_only='0',unreviewed_only='1',failure_and_unreviewed='0'),dict(all_checked_pass='0',failure_only='1',unreviewed_only='0',failure_and_unreviewed='1'),dict(all_checked_pass='0',failure_only='1',unreviewed_only='0',failure_and_unreviewed='1'),dict(all_checked_pass='1',failure_only='0',unreviewed_only='1',failure_and_unreviewed='0')])
  self.assertEqual([x['cell_scope'] for x in r],['supplied_endpoint','cross_combination','cross_combination','supplied_endpoint'])
 def test_unused_duplicate(self):
  r=good('unused-duplicate')['cells'];self.assertEqual(r[3]['relational_qualification'],'satisfied_on_supplied_budget');self.assertTrue(all(x['relational_counts']['actual_valid_rows']==1 and x['strict_path_check_status']=='checked_fail' for x in r[3]['relationships']))
 def test_allowed_absent(self):
  r=good('allowed-absent')['cells'][3];self.assertEqual(r['relational_qualification'],'satisfied_on_supplied_budget');self.assertEqual(r['relationships'][0]['relational_counts']['allowed_nonapplicable_rows'],1);self.assertEqual(r['relationships'][0]['strict_path_check_status'],'checked_fail')
 def test_empty_and_typed(self):
  r=good('empty')['cells'];self.assertTrue(all(x['path_counts']['unreviewed_only']=='2' for x in r));self.assertTrue(all(x['relational_qualification']=='empty_supplied_rows' for x in r))
  r=good('typed')['cells'];self.assertTrue(all(x['relationships'][0]['strict_path_check_status']=='checked_pass' and x['relationships'][1]['strict_path_check_status']=='checked_pass' for x in r))
 def test_valid_other_cell_refusal(self):
  q=load('cross-permissive');q['graph_cells']['c0p0']=copy.deepcopy(q['graph_cells']['c1p1']);g=q['graph_cells']['c0p0'];r=call(g['request'],G);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertEqual(sha(r.stdout),g['stdout_sha256'])
  z=call(q);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b'',b'{"error":"INVALID_DECLARED_PATH_HANDOFF"}\n'))
 def test_valid_topology_drift(self):
  q=load('cross-permissive');g=q['graph_cells']['c0p0']['request'];g['graph']['steps'][0]['step_id']='different-unchecked-step';z=call(g['graph'],DAG);self.assertEqual((z.returncode,z.stderr),(0,b''));g['graph_receipt_sha256']=sha(z.stdout[:-1]);z=call(g,G);self.assertEqual((z.returncode,z.stderr),(0,b''));q['graph_cells']['c0p0']['stdout_sha256']=sha(z.stdout)
  z=call(q);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b'',b'{"error":"INVALID_DECLARED_PATH_HANDOFF"}\n'))
 def test_receipt_mapping_refusals(self):
  q=load('cross-permissive')
  for f in (lambda z:z['reference_change'].update(stdout_sha256='0'*64),lambda z:z['graph_cells']['c0p0'].update(stdout_sha256='0'*64),lambda z:z['relation_mapping'].__setitem__(1,z['relation_mapping'][0]),lambda z:z['graph_cells']['c0p0']['request']['relationships'][0].update(receipt_sha256=z['reference_change']['request']['cells']['c0p0']['request']['relationships'][0]['stdout_sha256']),lambda z:z['graph_cells']['c0p0']['request']['relationships'][0].update(child_keys=['y'])):
   x=copy.deepcopy(q);f(x);r=call(x);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_DECLARED_PATH_HANDOFF"}\n'))
  for b in (b'{"x":1,"x":2}',b'{"x":NaN}',b'\xff'):r=call(b);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_four_composite_mapped_relations(self):
  # The original DAG allows one producer per generated child. Use four distinct
  # join parents, with explicit unchecked common upstream to the other three.
  fk=ROOT/'portable_lattice/l07/foreign_key_audit.py';par=ROOT/'portable_lattice/l07/parallel-reference-quality-contract/parallel_contract.py';qentry=ROOT/'portable_lattice/l07/parallel-reference-change-decomposition/change_decomposition.py'
  ids=['source-a','parent-b','parent-c','parent-d'];child='target-e';steps=[dict(step_id='unchecked',inputs=[ids[0]],outputs=ids[1:]),dict(step_id='join',inputs=ids,outputs=[child])]
  mapping=[dict(parent_dataset_id=x,step_id='join',child_dataset_id=child) for x in ids];pkeys=['pk','tag'];qc={};gc={}
  def rows(values):return [dict((k,v) for i in range(4) for k,v in ((f'x{i}',x),(f't{i}',f'group{i}'))) for x in values]
  def parents(values):return [[dict(pk=x,tag=f'group{i}') for x in values] for i in range(4)]
  def actual(entry,req):
   z=call(req,entry);self.assertEqual((z.returncode,z.stderr),(0,b''));return z.stdout
  a,b=[False,0],[-0.0,0.0]
  for label,cv,pv in [('c0p0',a,a),('c0p1',a,b),('c1p0',b,a),('c1p1',b,b)]:
   ch=rows(cv);ps=parents(pv);rels=[];links=[];arrays=dict(zip(ids,ps));arrays[child]=ch
   for i,p in enumerate(ps):
    ck=[f'x{i}',f't{i}'];fr=actual(fk,dict(parents=p,children=ch,parent_keys=pkeys,child_keys=ck))
    rels.append(dict(parents=p,parent_keys=pkeys,child_keys=ck,stdout_sha256=sha(fr),absent_policy='allowed',null_policy='withheld',max_violating_rows=2,max_withheld_rows=2));links.append(dict(**mapping[i],parent_keys=pkeys,child_keys=ck,receipt_sha256=sha(fr[:-1])))
   pr=dict(children=ch,relationships=rels,max_any_violating_rows=2,max_any_withheld_rows=2);qc[label]=dict(request=pr,stdout_sha256=sha(actual(par,pr)))
   graph=dict(datasets=[dict(dataset_id=k,kind='external' if k==ids[0] else 'generated',sha256=sha(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode('utf-8'))) for k,v in arrays.items()],steps=steps);dr=actual(DAG,graph)
   gr=dict(graph=graph,graph_receipt_sha256=sha(dr[:-1]),row_digest_domain='utf8_sorted_json_rows_v1',dataset_rows=[dict(dataset_id=k,rows=v) for k,v in arrays.items()],relationships=links,source_dataset_id=ids[0],target_dataset_id=child);gc[label]=dict(request=gr,stdout_sha256=sha(actual(G,gr)))
  qr=dict(cells=qc,row_pairs=[[0,0],[1,1]]);req=dict(reference_change=dict(request=qr,stdout_sha256=sha(actual(qentry,qr))),graph_cells=gc,relation_mapping=mapping);z=call(req);self.assertEqual((z.returncode,z.stderr),(0,b''));r=json.loads(z.stdout)
  for index,(k,report) in enumerate(zip(CELLS,r['cells'])):
   counts,details=oracle(qc[k]['request'],gc[k]['request'],mapping);self.assertEqual(report['path_counts'],counts);self.assertEqual(report['unchecked_transition_count'],3);self.assertEqual(report['declared_path_count'],'4');self.assertEqual(len(report['relationships']),4);self.assertEqual(report['relational_qualification'],'satisfied_on_supplied_budget')
   self.assertEqual(report['path_counts'],dict(all_checked_pass='1',failure_only='0',unreviewed_only='3',failure_and_unreviewed='0') if index in (0,3) else dict(all_checked_pass='0',failure_only='1',unreviewed_only='0',failure_and_unreviewed='3'))
   self.assertEqual([(x['parent_unique_count'],x['child_valid_count'],x['strict_path_check_status']) for x in report['relationships']],details)
  # All source receipts remain independently valid, but repeating the same
  # parent/step/child would duplicate a mapped transition and the supplied
  # second parent array differs in its literal tag. No collapse is valid.
  bad=copy.deepcopy(req);bad['relation_mapping'][1]=bad['relation_mapping'][0];self.assertNotEqual(qc['c0p0']['request']['relationships'][0]['parents'],qc['c0p0']['request']['relationships'][1]['parents'])
  self.assertEqual(sha(actual(G,gc['c0p0']['request'])),gc['c0p0']['stdout_sha256']);r=call(bad);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_DECLARED_PATH_HANDOFF"}\n'))
 def test_pins(self):
  q=load('cross-permissive');pins=json.loads((P/'SOURCE_PINS.json').read_text())
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);e=root/ENTRY.relative_to(ROOT);e.parent.mkdir(parents=True);e.write_bytes(ENTRY.read_bytes());marker=root/'marker'
   for x in pins:
    p=root/x['path'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/x['path']).read_bytes())
   self.assertEqual(call(q,e).returncode,0)
   for x in pins:
    p=root/x['path'];b=p.read_bytes();c=('open('+repr(str(marker))+').close()\n').encode();p.write_bytes(c+b' '*(len(b)-len(c)));r=call(q,e);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());p.unlink();r=call(q,e);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));p.write_bytes(b)
if __name__=='__main__':unittest.main()
