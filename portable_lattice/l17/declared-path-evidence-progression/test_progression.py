import collections,copy,hashlib,json,random,subprocess,sys,tempfile,unittest,shutil
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'progression.py'
G=ROOT/'portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py';DAG=ROOT/'portable_lattice/l17/provenance_dag.py';FK=ROOT/'portable_lattice/l07/foreign_key_audit.py'
MASKS=('all_checked_pass','failure_only','unreviewed_only','failure_and_unreviewed')
def canon(v,ascii=True):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=ascii,allow_nan=False).encode('ascii' if ascii else 'utf-8')
def sha(v,ascii=True):return hashlib.sha256(canon(v,ascii)).hexdigest()
def call(p,q=None,raw=None):return subprocess.run([sys.executable,'-I','-B',str(p)],input=canon(q) if raw is None else raw,capture_output=True,timeout=60)
def actual(p,q):
 r=call(p,q);assert r.returncode==0,r.stderr;return json.loads(r.stdout)
def fr(n,d):return dict(numerator=n,denominator=d)
def step(i,p,c):return dict(step_id=i,inputs=[p],outputs=[c])
def build(ts):
 result={}
 for p,s,c in ts:
  z=result.setdefault(s,dict(step_id=s,inputs=[],outputs=[]))
  if p not in z['inputs']:z['inputs'].append(p)
  if c not in z['outputs']:z['outputs'].append(c)
 return list(result.values())
def nom(t,limit=fr(1,2)):
 p,s,c=t;return dict(parent_dataset_id=p,step_id=s,child_dataset_id=c,min_traversal_fraction=limit)

G4=ROOT/'portable_lattice/l17/declared-path-evidence-contract/path_contract.py'
def graph(steps,checks,source='source-secret',target='target-secret'):
 ids={source,target}|{x for s in steps for x in s['inputs']+s['outputs']};produced={x for s in steps for x in s['outputs']}
 ts=sorted((p,s["step_id"],c) for s in steps for p in s["inputs"] for c in s["outputs"])
 used={x for t in checks for x in (t[0],t[2])};rows={i:[{'id':1}] for i in used}
 for j,t in enumerate(ts):
  if t in checks:rows[t[2]][0]['ref_'+str(j)]=1 if checks[t]=='pass' else 2
 graph=dict(datasets=[dict(dataset_id=i,kind='generated' if i in produced else 'external',sha256=sha(rows[i],False) if i in rows else hashlib.sha256(i.encode()).hexdigest()) for i in sorted(ids)],steps=steps)
 links=[]
 for j,(p,s,c) in enumerate(ts):
  if (p,s,c) in checks:
   ck=['ref_'+str(j)];q=dict(parents=rows[p],children=rows[c],parent_keys=['id'],child_keys=ck)
   links.append(dict(parent_dataset_id=p,step_id=s,child_dataset_id=c,parent_keys=['id'],child_keys=ck,receipt_sha256=sha(actual(FK,q))))
 return dict(graph=graph,graph_receipt_sha256=sha(actual(DAG,graph)),row_digest_domain='utf8_sorted_json_rows_v1',dataset_rows=[dict(dataset_id=i,rows=rows[i]) for i in sorted(used)],relationships=links,source_dataset_id=source,target_dataset_id=target)
def request(g,ns,all_min=fr(1,1),any_min=fr(1,1)):
 return dict(graph_request=g,graph_receipt_sha256=sha(actual(G,g)),nominations=ns,min_all_checked_pass_fraction=all_min,min_any_nominated_checked_pass_fraction=any_min)
def bound(q):
 p=call(G4,q);assert p.returncode==0 and not p.stderr,p.stderr;return dict(request=q,stdout_sha256=hashlib.sha256(p.stdout).hexdigest())
def pair(a,b):return dict(before=bound(a),after=bound(b))
def sample():
 t=('source-secret','step-one','A');u=('source-secret','step-two','B');v=('A','join','target-secret');w=('B','join','target-secret');steps=build([t,u,v,w]);ns=[nom(t),nom(u)]
 return pair(request(graph(steps,{t:'pass',u:'fail',v:'pass',w:'pass'}),ns,fr(1,2),fr(1,2)),request(graph(steps,{t:'fail',u:'pass',v:'pass',w:'pass'}),ns,fr(1,2),fr(1,2)))
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(ENTRY,q);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertNotIn(b'source-secret',r.stdout);self.assertNotIn(b'target-secret',r.stdout);return json.loads(r.stdout)
 def test_equal_bounds_path_evidence_turnover(self):
  q=sample();r=self.good(q);x=r['clauses'][0]
  self.assertEqual(x['before']['known_count'],'1');self.assertEqual(x['after']['known_count'],'1')
  self.assertEqual(x['support_transition_matrix']['known']['excluded'],'1')
  self.assertEqual(x['support_transition_matrix']['excluded']['known'],'1')
  self.assertEqual(x['transition'],'stable_met')

 def bad(self,q):
  r=call(ENTRY,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def one(self,st):
  t=('source-secret','step-one','target-secret');return request(graph(build([t]),{} if st is None else {t:st}),[nom(t,fr(1,1))])
 def test_known_possible_definite_transitions(self):
  a,b,c=self.one(None),self.one('pass'),self.one('fail')
  for x,y,expected in [(a,b,'newly_met'),(b,a,'became_withheld_from_met'),(b,c,'definite_regression'),(c,a,'became_withheld_from_not_met'),(c,b,'definite_recovery')]:
   r=self.good(pair(x,y));self.assertEqual(r['overall_transition'],expected);self.assertEqual(r['clauses'][0]['transition'],expected)
 def test_no_path_and_offroute(self):
  t=('source-secret','off','A');g=graph(build([t]),{t:'pass'});q=request(g,[nom(t)])
  r=self.good(pair(q,q));self.assertEqual(r['declared_path_count'],'0');self.assertTrue(r['no_declared_path']);self.assertEqual(r['overall_transition'],'stable_withheld');self.assertIsNone(r['clauses'][0]['known_fraction_delta'])
  v=('source-secret','route','target-secret');g=graph(build([t,v]),{t:'pass',v:'pass'});q=request(g,[nom(t)])
  r=self.good(pair(q,q));self.assertEqual(r['clauses'][2]['structural_path_count'],'0');self.assertEqual(r['clauses'][2]['support_transition_matrix']['excluded']['excluded'],'1')
 def test_overlapping_nomination_union(self):
  t=('source-secret','p','A');u=('A','q','B');v=('A','r','C');w=('B','join','target-secret');z=('C','join','target-secret');ts=[t,u,v,w,z];ns=[nom(t,fr(1,1)),nom(u)]
  ba={x:'pass' for x in ts};bb={x:'pass' for x in ts if x!=t}
  q=pair(request(graph(build(ts),ba),ns),request(graph(build(ts),bb),ns));r=self.good(q)
  self.assertEqual([x['structural_path_count'] for x in r['clauses'][2:]],['2','1'])
  self.assertEqual(r['clauses'][1]['support_transition_matrix']['known']['known'],'1')
  self.assertEqual(r['clauses'][1]['support_transition_matrix']['known']['possible_only'],'1')
  self.assertEqual(r['clauses'][1]['after']['evidence_ceiling_count'],'2')
 def test_valid_reordered_inventory_and_changed_keys_refused(self):
  q=sample();b=copy.deepcopy(q['after']['request']);g=b['graph_request'];g['graph']['datasets'].reverse();g['graph']['steps'].reverse()
  for step in g['graph']['steps']:step['inputs'].reverse()
  g['graph_receipt_sha256']=sha(actual(DAG,g['graph']));b['graph_receipt_sha256']=sha(actual(G,g));z=copy.deepcopy(q);z['after']=bound(b);self.good(z)
  b=copy.deepcopy(q['after']['request']);g=b['graph_request'];link=g['relationships'][0];rows={z['dataset_id']:z['rows'] for z in g['dataset_rows']};rows[link['child_dataset_id']][0]['alternate']=rows[link['child_dataset_id']][0][link['child_keys'][0]]
  for d in g['graph']['datasets']:
   if d['dataset_id'] in rows:d['sha256']=sha(rows[d['dataset_id']],False)
  link['child_keys']=['alternate'];link['receipt_sha256']=sha(actual(FK,dict(parents=rows[link['parent_dataset_id']],children=rows[link['child_dataset_id']],parent_keys=link['parent_keys'],child_keys=link['child_keys'])))
  g['graph_receipt_sha256']=sha(actual(DAG,g['graph']));b['graph_receipt_sha256']=sha(actual(G,g));z=copy.deepcopy(q);z['after']=bound(b);self.bad(z)
 def test_seeded_tiny_path_oracle(self):
  rng=random.Random(1717)
  for _ in range(5):
   ids=['source-secret','A','B','C','target-secret'];ts=[]
   for j in range(1,len(ids)):
    for i in range(j):
     if rng.randrange(2) or i==j-1:ts.append((ids[i],f'step-{j}',ids[j]))
   steps=build(ts);ns=[nom(t) for t in rng.sample(ts,min(3,len(ts)))]
   def selection():return {t:rng.choice(['pass','fail']) for t in ts if rng.randrange(2)}
   a,b=request(graph(steps,selection()),ns,fr(1,2),fr(1,2)),request(graph(steps,selection()),ns,fr(1,2),fr(1,2))
   q=pair(a,b);r=self.good(q)
   def status(g):
    return {(x['parent_dataset_id'],x['step_id'],x['child_dataset_id']):x['path_status'] for x in actual(G,g)['transition_statuses']}
   l,h=status(a['graph_request']),status(b['graph_request']);adj=collections.defaultdict(list)
   for e in l:adj[e[0]].append(e)
   paths=[]
   def walk(x,path):
    if x=='target-secret':paths.append(path);return
    for e in adj[x]:walk(e[2],path+[e])
   walk('source-secret',[])
   names=[(x['parent_dataset_id'],x['step_id'],x['child_dataset_id']) for x in ns]
   def grade(path,st,kind):
    if kind==0:
     s={st[e] for e in path};return 'excluded' if 'checked_fail' in s else 'possible_only' if 'unreviewed' in s else 'known'
    select=names if kind==1 else [names[kind-2]]
    s={st[e] for e in path if e in select};return 'known' if 'checked_pass' in s else 'possible_only' if 'unreviewed' in s else 'excluded'
   self.assertEqual(r['declared_path_count'],str(len(paths)))
   for i,x in enumerate(r['clauses']):
    z=collections.Counter((grade(p,l,i),grade(p,h,i)) for p in paths)
    self.assertEqual(x['support_transition_matrix'],{a:{b:str(z[a,b]) for b in ('known','possible_only','excluded')} for a in ('known','possible_only','excluded')})
 def test_4096_path_boundary_no_expansion(self):
  steps=[];prior=['source-secret']
  for i in range(12):
   now=[f'a{i}',f'b{i}'];steps.append(dict(step_id=f'p{i}',inputs=prior,outputs=now));prior=now
  steps.append(dict(step_id='final',inputs=prior,outputs=['target-secret']))
  g=graph(steps,{});a=request(g,[nom(('source-secret','p0','a0')),nom(('source-secret','p0','b0'))]);r=self.good(pair(a,a))
  self.assertEqual(r['declared_path_count'],'4096');self.assertEqual(r['clauses'][0]['support_transition_matrix']['possible_only']['possible_only'],'4096')
 def test_tamper_thresholds_topology_and_four_pins(self):
  q=sample()
  z=copy.deepcopy(q);z['after']['stdout_sha256']='0'*64;self.bad(z)
  b=copy.deepcopy(q['after']['request']);b['min_all_checked_pass_fraction']=fr(1,1);z=copy.deepcopy(q);z['after']=bound(b);self.bad(z)
  t=('source-secret','new-route','target-secret');b=request(graph(build([t]),{}),[nom(t)]);z=copy.deepcopy(q);z['after']=bound(b);self.bad(z)
  for raw in (b'{"before":{},"before":{}}',b'\xff',b' '*(2*1048576+4097)):
   x=call(ENTRY,raw=raw);self.assertEqual((x.returncode,x.stdout),(2,b''))
  deps=json.loads((P/'SOURCE_PINS.json').read_text());self.assertEqual(len(deps),4)
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);entry=root/ENTRY.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(ENTRY,entry);marker=root/'marker'
   for d in deps:
    p=root/d['path'];p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d['path'],p)
   self.assertEqual(call(entry,q).returncode,0)
   for d in deps:
    p=root/d['path'];b=p.read_bytes();code=("open("+repr(str(marker))+").close()\n").encode();p.write_bytes(code+b' '*(len(b)-len(code)));x=call(entry,q);self.assertEqual((x.returncode,x.stdout,x.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());p.write_bytes(b)
if __name__=='__main__':unittest.main()

