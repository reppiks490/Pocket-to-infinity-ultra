import copy,hashlib,json,random,shutil,subprocess,sys,tempfile,unittest
from collections import Counter
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'revalidation.py';G=ROOT/'portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py';B=ROOT/'portable_lattice/l17/relationship-support-bottleneck/bottleneck.py';R=ROOT/'portable_lattice/l17/nominated-route-family/routes.py';DAG=ROOT/'portable_lattice/l17/provenance_dag.py';FK=ROOT/'portable_lattice/l07/foreign_key_audit.py'
def canon(v,ascii=True):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=ascii,allow_nan=False).encode('ascii' if ascii else 'utf-8')
def sha(v,ascii=True):return hashlib.sha256(canon(v,ascii)).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=90)
def get(p,q):
 r=call(p,q);assert r.returncode==0 and not r.stderr,r.stderr;return json.loads(r.stdout)
def edge(p,s,c):return dict(parent_dataset_id=p,step_id=s,child_dataset_id=c)
def step(i,ins,outs):return dict(step_id=i,inputs=ins,outputs=outs)
def make(rows,checks=None,alternate=(),steps=None,paths=None):
 steps=steps or [step('p',['R'],['A']),step('q',['A'],['T'])]
 paths=paths or [[('R','p','A'),('A','q','T')]]
 produced={x for s in steps for x in s['outputs']};nodes={x for s in steps for x in s['inputs']+s['outputs']}
 graph=dict(datasets=[dict(dataset_id=i,kind='generated' if i in produced else 'external',sha256=sha(rows[i],False)) for i in sorted(nodes)],steps=steps)
 triples=[(p,s['step_id'],c) for s in steps for p in s['inputs'] for c in s['outputs']];checks=triples if checks is None else checks;rel=[]
 for e in checks:
  p,s,c=e;pk,ck=(['alt'],['altref']) if e in alternate else (['id'],['ref'])
  f=get(FK,dict(parents=rows[p],children=rows[c],parent_keys=pk,child_keys=ck));rel.append(dict(edge(*e),parent_keys=pk,child_keys=ck,receipt_sha256=sha(f)))
 used={x for p,s,c in checks for x in (p,c)}
 g=dict(graph=graph,graph_receipt_sha256=sha(get(DAG,graph)),row_digest_domain='utf8_sorted_json_rows_v1',dataset_rows=[dict(dataset_id=i,rows=rows[i]) for i in sorted(used)],relationships=rel,source_dataset_id='R',target_dataset_id='T')
 b=dict(relationship_request=g,relationship_receipt_sha256=sha(get(G,g)));q=dict(bottleneck_request=b,bottleneck_receipt_sha256=sha(get(B,b)),routes=[[edge(*e) for e in path] for path in paths])
 return dict(request=q,receipt_sha256=sha(get(R,q)))
def rows():
 return {i:[dict(id=1,ref=1,alt='k',altref='k',payload='synthetic-'+i)] for i in ('R','A','T')}
def q(a,b):return dict(before=a,after=b)
class Test(unittest.TestCase):
 def good(self,x):
  r=call(CLI,x);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertNotIn(b'synthetic-',r.stdout);return json.loads(r.stdout)
 def bad(self,x):
  r=call(CLI,x);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_bound_payload_change_same_pass(self):
  a=rows();b=copy.deepcopy(a);b['A'][0]['payload']='synthetic-change'
  r=self.good(q(make(a),make(b)))['routes'][0];self.assertEqual(r['dataset_digest_changes_both_bound'],1);self.assertEqual(r['dataset_digest_changes_not_both_bound'],0)
  self.assertEqual(r['evidence_class_before'],r['evidence_class_after']);self.assertEqual(r['transition_status_changed_count'],0)
 def test_contract_change_same_claim_and_status(self):
  a=rows();r=self.good(q(make(a),make(a,alternate=[('R','p','A')])))['routes'][0]
  self.assertEqual(r['contract_counts']['changed_checked'],1);self.assertEqual(r['dataset_digest_changes_both_bound'],0);self.assertEqual(r['transition_status_changed_count'],0)
 def test_unbound_label_and_new_check(self):
  a=rows();b=copy.deepcopy(a);b['T'][0]['payload']='synthetic-different';r=self.good(q(make(a,checks=[('R','p','A')]),make(b,checks=[('R','p','A')])))['routes'][0]
  self.assertEqual(r['dataset_digest_changes_not_both_bound'],1)
  x=self.good(q(make(a,checks=[]),make(a)))['routes'][0];self.assertEqual(x['contract_counts']['added_check'],2);self.assertEqual(x['evidence_class_after'],'all_checked_pass')
 def test_fail_and_empty_child(self):
  a=rows();b=copy.deepcopy(a);b['A'][0]['ref']=2;r=self.good(q(make(a),make(b)))['routes'][0]
  self.assertEqual(r['evidence_class_after'],'failure_only');self.assertEqual(r['transition_status_changed_count'],1)
  b=copy.deepcopy(a);b['T']=[];r=self.good(q(make(a),make(b)))['routes'][0]
  self.assertEqual(r['evidence_class_after'],'unreviewed_only');self.assertEqual(r['transition_detail_changed_count'],1)
 def test_reordered_graph_same_topology_and_route_change_refusal(self):
  a=rows();z=make(a,steps=[step('q',['A'],['T']),step('p',['R'],['A'])]);self.good(q(make(a),z))
  a=rows();a['B']=[dict(id=1,ref=1,alt='k',altref='k')]
  st=[step('p',['R'],['A','B']),step('q',['A','B'],['T'])]
  self.bad(q(make(a,steps=st,paths=[[('R','p','A'),('A','q','T')]]),make(a,steps=st,paths=[[('R','p','B'),('B','q','T')]])))
 def test_seeded_direct_counts(self):
  rng=random.Random(1703)
  for _ in range(6):
   a=rows();b=copy.deepcopy(a);changed=set(i for i in a if rng.randrange(2))
   for i in changed:b[i][0]['payload']='synthetic-updated'
   choices=[('R','p','A'),('A','q','T')];c1=[e for e in choices if rng.randrange(2)];c2=[e for e in choices if rng.randrange(2)]
   def bound(cs):return {x for p,s,c in cs for x in (p,c)}
   r=self.good(q(make(a,c1),make(b,c2)))['routes'][0]
   self.assertEqual(r['dataset_digest_changes_both_bound'],len(changed&bound(c1)&bound(c2)))
   self.assertEqual(r['dataset_digest_changes_not_both_bound'],len(changed-(bound(c1)&bound(c2))))
   self.assertEqual(r['contract_counts']['added_check'],len(set(c2)-set(c1)));self.assertEqual(r['contract_counts']['removed_check'],len(set(c1)-set(c2)))
 def test_stale_and_missing_receipt(self):
  a=make(rows());z=copy.deepcopy(a);z['receipt_sha256']='0'*64;self.bad(q(a,z));self.bad(b'{"before":{},"before":{}}')
 def test_all_literal_runtime_gates(self):
  a=make(rows());x=q(a,a);deps=[G,B,R,DAG,FK]
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for p in deps:
    z=root/p.relative_to(ROOT);z.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,z)
   for p in deps:
    z=root/p.relative_to(ROOT);b=z.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';z.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(cli,x);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));z.unlink()
    r=call(cli,x);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));z.write_bytes(b)
if __name__=='__main__':unittest.main()
