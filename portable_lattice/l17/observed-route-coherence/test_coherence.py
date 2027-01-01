import copy,hashlib,json,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'coherence.py'
K=ROOT/'portable_lattice/l07/observed-chain-continuity/observed_chain_continuity.py'
C=ROOT/'portable_lattice/l17/nominated-route-revalidation/revalidation.py'
G=ROOT/'portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py';B=ROOT/'portable_lattice/l17/relationship-support-bottleneck/bottleneck.py';R=ROOT/'portable_lattice/l17/nominated-route-family/routes.py';DAG=ROOT/'portable_lattice/l17/provenance_dag.py';FK=ROOT/'portable_lattice/l07/foreign_key_audit.py'
def canon(v,ascii=True):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=ascii,allow_nan=False).encode('ascii' if ascii else 'utf-8')
def sha(v,ascii=True):return hashlib.sha256(canon(v,ascii)).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=180)
def get(p,q):
 r=call(p,q);assert r.returncode==0 and not r.stderr,r.stderr;return json.loads(r.stdout)
def digest(p,q):
 r=call(p,q);assert r.returncode==0 and not r.stderr,r.stderr;return hashlib.sha256(r.stdout).hexdigest()
def edge(p,s,c):return dict(parent_dataset_id=p,step_id=s,child_dataset_id=c)
def step(i,p,c):return dict(step_id=i,inputs=[p],outputs=[c])
def base():
 return dict(child_keys=['fk'],bridge_keys=['id'],bridge_parent_keys=['target'],parent_keys=['pk'],child_identity_keys=['cid'],bridge_identity_keys=['bid'],terminal_identity_keys=['tid'],before=dict(children=[dict(cid='synthetic-c',fk=1)],bridges=[dict(id=1,bid='synthetic-b1',target=0),dict(id=2,bid='synthetic-b2',target=1)],parents=[dict(pk=0,tid=False),dict(pk=1,tid=0)]),after=dict(children=[dict(cid='synthetic-c',fk=2)],bridges=[dict(id=1,bid='synthetic-b1',target=0),dict(id=2,bid='synthetic-b2',target=1)],parents=[dict(pk=0,tid=False),dict(pk=1,tid=0)]))
def build_cside(k,side,alternative=False):
 t=k[side];ids={'P':t['parents'],'B':t['bridges'],'C':t['children']}
 steps=[step('p','P','B'),step('q','B','C')];graph=dict(datasets=[dict(dataset_id=i,kind='external' if i=='P' else 'generated',sha256=sha(v,False)) for i,v in sorted(ids.items())],steps=steps)
 edges=[('P','p','B',k['parent_keys'],k['bridge_parent_keys']),('B','q','C',k['bridge_keys'],k['child_keys'])]
 if alternative:edges[1]=('B','q','C',['bid'],['cid'])
 rel=[]
 for p,s,c,pk,ck in edges:
  f=get(FK,dict(parents=ids[p],children=ids[c],parent_keys=pk,child_keys=ck));rel.append(dict(edge(p,s,c),parent_keys=pk,child_keys=ck,receipt_sha256=sha(f)))
 g=dict(graph=graph,graph_receipt_sha256=sha(get(DAG,graph)),row_digest_domain='utf8_sorted_json_rows_v1',dataset_rows=[dict(dataset_id=i,rows=v) for i,v in sorted(ids.items())],relationships=rel,source_dataset_id='P',target_dataset_id='C')
 b=dict(relationship_request=g,relationship_receipt_sha256=sha(get(G,g)));q=dict(bottleneck_request=b,bottleneck_receipt_sha256=sha(get(B,b)),routes=[[edge('P','p','B'),edge('B','q','C')]])
 return dict(request=q,receipt_sha256=sha(get(R,q)))
def make(k=None,route_k=None,alternate=False):
 k=base() if k is None else k;rk=k if route_k is None else route_k;c={s:build_cside(rk,s,alternate) for s in ('before','after')}
 return dict(chain_request=k,chain_stdout_sha256=digest(K,k),route_request=c,route_stdout_sha256=digest(C,c),binding=dict(child_dataset_id='C',bridge_dataset_id='B',terminal_dataset_id='P',terminal_bridge_step_id='p',bridge_child_step_id='q'))
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertNotIn(b'synthetic-',r.stdout);return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_route_pass_reached_change(self):
  r=self.good(make());self.assertEqual(r['route_class_before'],'all_checked_pass');self.assertEqual(r['route_class_after'],'all_checked_pass');self.assertEqual(r['shared_resolved_reached_identity_changes'],dict(bridge=1,terminal=1,either=1,both=1))
 def test_unreachable_orphan(self):
  k=base();k['after']=copy.deepcopy(k['before']);k['after']['bridges'][1]['target']=99;r=self.good(make(k))
  self.assertEqual(r['route_class_after'],'failure_only');self.assertEqual(r['sides']['after']['reached_terminal_valid_count'],1);self.assertEqual(r['sides']['after']['unreached_bridge_fk_failure_count'],1)
 def test_empty_and_unavailable(self):
  k=base();k['after']['children']=[];r=self.good(make(k));self.assertEqual(r['route_class_after'],'unreviewed_only');self.assertEqual(r['shared_child_count'],0);self.assertEqual(r['shared_resolved_reached_identity_changes']['either'],0)
  k=base();k['after']['parents'][1]['tid']=False;r=self.good(make(k));self.assertEqual(r['route_class_after'],'all_checked_pass');self.assertEqual(r['shared_resolved_reached_identity_changes']['terminal'],0);self.assertEqual(r['shared_resolved_identity_unavailable_counts']['terminal'],1)
 def test_blocked_and_typed(self):
  k=base();k['after']['bridges'].append(copy.deepcopy(k['after']['bridges'][1]));r=self.good(make(k));self.assertEqual(r['route_class_after'],'failure_only');self.assertEqual(r['sides']['after']['reached_terminal_valid_count'],0)
  k=base();k['before']['parents'][0]['tid']=-0.0;k['after']['parents'][1]['tid']=0.0;r=self.good(make(k));self.assertEqual(r['shared_resolved_reached_identity_changes']['terminal'],1)
 def test_valid_rebound_other_data_or_contract_refused(self):
  k=base();rk=copy.deepcopy(k);rk['after']['bridges'].reverse();self.bad(make(k,rk))
  rk=copy.deepcopy(k);rk['after']['children'][0]['payload']='other';self.bad(make(k,rk))
  self.bad(make(k,alternate=True))
  q=make(k);q['binding']['bridge_dataset_id']='P';self.bad(q)
 def test_stale_and_shape(self):
  q=make()
  for f in [lambda x:x.update(chain_stdout_sha256='0'*64),lambda x:x.update(route_stdout_sha256='0'*64),lambda x:x.update(extra=True),lambda x:x['binding'].update(terminal_bridge_step_id='q'),lambda x:x['chain_request']['after']['children'].append(copy.deepcopy(x['chain_request']['after']['children'][0]))]:
   z=copy.deepcopy(q);f(z);self.bad(z)
  self.bad(b'{"chain_request":{},"chain_request":{}}')
 def test_seeded_and_actual_128_rows(self):
  rng=random.Random(1707)
  for _ in range(6):
   k=base();a=rng.choice([0,1]);b=rng.choice([0,1]);k['before']['children'][0]['fk']=a+1;k['after']['children'][0]['fk']=b+1
   r=self.good(make(k));self.assertEqual(r['shared_resolved_reached_identity_changes']['either'],int(a!=b));self.assertEqual(r['route_class_before'],r['route_class_after'])
  k=base()
  for s in ('before','after'):k[s]=dict(children=[dict(cid=i,fk=1) for i in range(126)],bridges=[dict(id=1,bid='bridge',target=0)],parents=[dict(pk=0,tid='terminal')])
  r=self.good(make(k));self.assertEqual(r['shared_child_count'],126);self.assertEqual(r['sides']['after']['reached_terminal_valid_count'],126)
 def test_eight_source_gates(self):
  q=make();deps=json.loads((P/'SOURCE_PINS.json').read_text());self.assertEqual(len(deps),8)
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry);marker=root/'marker'
   for d in deps:
    p=root/d['path'];p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d['path'],p)
   self.assertEqual(call(entry,q).returncode,0)
   for d in deps:
    p=root/d['path'];raw=p.read_bytes();code=('open('+repr(str(marker))+').close()\n').encode();p.write_bytes(code+b' '*(len(raw)-len(code)));r=call(entry,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());p.write_bytes(raw)
if __name__=='__main__':unittest.main()
