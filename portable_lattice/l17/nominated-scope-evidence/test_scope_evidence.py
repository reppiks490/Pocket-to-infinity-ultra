import collections,copy,hashlib,json,random,shutil,struct,subprocess,sys,tempfile,unittest
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'scope_evidence.py'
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

D=ROOT/'portable_lattice/l17/observed-route-coherence/coherence.py'
L=ROOT/'portable_lattice/l07/terminal-cohort-continuity/cohort_continuity.py'
M=ROOT/'portable_lattice/l07/reference-scope-continuity/scope_continuity.py'
def bind(k,bs=None,ts=None,contract=None,d=None):
 d=make(k) if d is None else d
 l=dict(chain_request=k,chain_stdout_sha256=digest(K,k))
 m=dict(cohort_request=l,cohort_stdout_sha256=digest(L,l),bridge_scope=[["synthetic-b1"]] if bs is None else bs,terminal_scope=[[False]] if ts is None else ts)
 return dict(coherence_request=d,coherence_stdout_sha256=digest(D,d),scope_request=m,scope_stdout_sha256=digest(M,m),contract=dict(min_shared=1,min_joint_retained=1,max_joint_lost=0,max_membership_unavailable=0,require_all_checked_pass_both=True) if contract is None else contract)
def stable():
 k=base();k['after']=copy.deepcopy(k['before']);return k
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertNotIn(b'synthetic-',r.stdout);return json.loads(r.stdout)
 def test_retained_and_lost(self):
  a=self.good(bind(stable()));b=self.good(bind(base()))
  self.assertEqual(a['evidence_disposition'],'met');self.assertEqual(b['evidence_disposition'],'not_met')
  self.assertEqual((a['route_classes'],b['route_classes']),({'before':'all_checked_pass','after':'all_checked_pass'},)*2)
  self.assertEqual(a['joint_scope_turnover']['retained'],1);self.assertEqual(b['joint_scope_turnover']['lost'],1)

 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_same_global_counts_different_scope(self):
  def model(after):
   k=base()
   for label,seq in (("before",range(4)),("after",after)):
    k[label]=dict(children=[dict(cid=f"synthetic-c{i}",fk=i) for i in range(4)],bridges=[dict(id=i,bid=f"synthetic-b{i+1}",target=seq[i]) for i in range(4)],parents=[dict(pk=i,tid=t) for i,t in enumerate((False,0,-0.0,0.0))])
   return k
  qa=bind(model((1,0,2,3)));qb=bind(model((0,1,3,2)))
  da=get(D,qa["coherence_request"]);db=get(D,qb["coherence_request"])
  for field in ("route_class_before","route_class_after","shared_joint","shared_resolved_reached_identity_changes"):self.assertEqual(da[field],db[field])
  x,y=self.good(qa),self.good(qb);self.assertEqual(x["joint_scope_turnover"]["lost"],1);self.assertEqual(y["joint_scope_turnover"]["retained"],1)
 def test_route_failure_not_scope_loss(self):
  k=stable();k["after"]["bridges"][1]["target"]=99
  q=bind(k);a=self.good(q);self.assertEqual(a["route_classes"]["after"],"failure_only");self.assertEqual(a["joint_scope_turnover"]["retained"],1);self.assertEqual(a["evidence_disposition"],"not_met")
  q["contract"]["require_all_checked_pass_both"]=False;b=self.good(q);self.assertEqual(b["evidence_disposition"],"met");self.assertEqual(b["criteria"]["require_all_checked_pass_both"]["status"],"not_requested")
 def test_literal_coverage_and_unknown(self):
  k=base();k["after"]["bridges"][1]["bid"]=None
  r=self.good(bind(k,bs=[["synthetic-b1"],["synthetic-absent"]],ts=[[False],[0]]))
  self.assertEqual(r["literal_scope_coverage"]["after"]["bridge"],dict(nominated=2,absent=1,unique=1,duplicate=0,reached_unique=0))
  self.assertEqual(r["joint_scope_turnover"]["membership_unavailable"],1);self.assertEqual(r["joint_scope_turnover"]["lost"],0)
  k=stable();k["after"]["parents"][1]["tid"]=False
  r=self.good(bind(k));self.assertEqual(r["literal_scope_coverage"]["after"]["terminal"]["duplicate"],1);self.assertEqual(r["joint_scope_turnover"]["membership_unavailable"],1)
  k=base();k["after"]["bridges"][1]["bid"]=None
  r=self.good(bind(k));self.assertIn(dict(states=["in","in","unavailable","out"],count=1),r["shared_scope_patterns"])
 def test_zero_shared_withheld_and_bound(self):
  k=stable();k["after"]["children"]=[]
  r=self.good(bind(k));self.assertEqual(r["evidence_disposition"],"withheld");self.assertEqual(r["roster"]["shared"],0);self.assertEqual(r["criteria"]["min_shared"]["status"],"withheld")
  k=stable()
  for s in ("before","after"):k[s]=dict(children=[dict(cid=i,fk=1) for i in range(126)],bridges=[dict(id=1,bid="synthetic-b1",target=0)],parents=[dict(pk=0,tid=False)])
  r=self.good(bind(k));self.assertEqual(r["roster"]["shared"],126);self.assertEqual(r["joint_scope_turnover"]["retained"],126)
 def test_seeded_direct_typed_oracle(self):
  def token(x):return type(x).__name__,struct.pack(">d",x) if type(x) is float else x
  def state(x,scope):return "in" if token(x) in [token(t) for t in scope] else "out"
  rng=random.Random(17017)
  for _ in range(4):
   k=stable();a,b=(rng.randrange(2) for _ in range(2));vals=(-0.0,0.0)
   for label,i in (("before",a),("after",b)):
    k[label]["children"][0]["fk"]=i+1
    for j,v in enumerate(vals):k[label]["parents"][j]["tid"]=v
   r=self.good(bind(k,ts=[[-0.0]]))
   exp=("in" if a==0 else "out",state(vals[a],[-0.0]),"in" if b==0 else "out",state(vals[b],[-0.0]))
   self.assertEqual(r["shared_scope_patterns"],[dict(states=list(exp),count=1)])
 def test_stale_scope_other_row_order_and_contract(self):
  q=bind(stable())
  for key in ("coherence_stdout_sha256","scope_stdout_sha256"):
   x=copy.deepcopy(q);x[key]="0"*64;self.bad(x)
  for key,val in (("min_shared",True),("min_joint_retained",129),("max_joint_lost",-1),("require_all_checked_pass_both",1)):
   x=copy.deepcopy(q);x["contract"][key]=val;self.bad(x)
  x=copy.deepcopy(q);x["scope_request"]["cohort_request"]["chain_stdout_sha256"]="0"*64;self.bad(x)
  k=stable();k["after"]["bridges"].reverse()
  x=bind(k,d=q["coherence_request"]);self.bad(x)
  self.bad(b'{"contract":{},"contract":{}}');self.bad(b' '*5242881);self.bad(b'\xff')
 def test_eleven_pin_gates(self):
  q=bind(stable());deps=json.loads((P/"SOURCE_PINS.json").read_text());self.assertEqual(len(deps),11)
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry);marker=root/"marker"
   for d in deps:
    p=root/d["path"];p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d["path"],p)
   self.assertEqual(call(entry,q).returncode,0)
   for d in deps:
    p=root/d["path"];b=p.read_bytes();code=("open("+repr(str(marker))+").close()\n").encode();p.write_bytes(code+b" "*(len(b)-len(code)));r=call(entry,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b"",b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());p.write_bytes(b)
if __name__=='__main__':unittest.main()

