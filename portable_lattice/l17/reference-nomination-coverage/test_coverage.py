import copy,hashlib,json,subprocess,sys,unittest,functools,tempfile,collections
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'reference_nomination.py'
R=ROOT/'portable_lattice/l07/parallel-reference-declared-path-handoff/path_handoff.py'
Q=ROOT/'portable_lattice/l07/parallel-reference-change-decomposition/change_decomposition.py'
PAR=ROOT/'portable_lattice/l07/parallel-reference-quality-contract/parallel_contract.py'
FK=ROOT/'portable_lattice/l07/foreign_key_audit.py'
G=ROOT/'portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py'
DAG=ROOT/'portable_lattice/l17/provenance_dag.py'
I=ROOT/'portable_lattice/l17/parallel-nomination-coverage-contract/parallel_nomination.py'
G4=ROOT/'portable_lattice/l17/declared-path-evidence-contract/path_contract.py'
CELLS=('c0p0','c0p1','c1p0','c1p1')
MASKS=('all_checked_pass','failure_only','unreviewed_only','failure_and_unreviewed')
def canon(v,asc=True):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=asc,allow_nan=False).encode('ascii' if asc else 'utf-8')
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=1000)
def actual(p,q):
 r=call(p,q);assert (r.returncode,r.stderr)==(0,b''),(p.name,r.stderr);return r.stdout
def bind(p,q):return dict(request=q,stdout_sha256=sha(actual(p,q)))
def fr(n,d):return dict(numerator=n,denominator=d)
def edge(x):return dict(zip(('parent_dataset_id','step_id','child_dataset_id'),x))
A=('synthetic-a','synthetic-join','synthetic-target');B=('synthetic-b','synthetic-join','synthetic-target')
SA=('synthetic-source','synthetic-up-a','synthetic-a');SB=('synthetic-source','synthetic-up-b','synthetic-b')
def nom(x):return dict(**edge(x),min_traversal_fraction=fr(1,2))
def policy(gr,sets,k,minf):
 raw=actual(G,gr);q=dict(policies=[bind(G4,dict(graph_request=gr,graph_receipt_sha256=sha(raw[:-1]),nominations=[nom(x) for x in ns],min_all_checked_pass_fraction=fr(0,1),min_any_nominated_checked_pass_fraction=fr(0,1))) for ns in sets],minimum_covering_policies_per_path=k,min_path_fraction=minf)
 return bind(I,q)
@functools.lru_cache(None)
def handoff(mode='diamond'):
 ids=['synthetic-source','synthetic-a','synthetic-b','synthetic-target'];mapping=[edge(A),edge(B)];qc={};gc={}
 steps=[dict(step_id=SA[1],inputs=[SA[0]],outputs=[SA[2]]),dict(step_id=SB[1],inputs=[SB[0]],outputs=[SB[2]]),dict(step_id=A[1],inputs=[A[0],B[0]],outputs=[A[2]])]
 if mode=='long':
  ids+=['synthetic-x','synthetic-y','synthetic-z','synthetic-w']
  steps=[dict(step_id='synthetic-sx',inputs=[ids[0]],outputs=[ids[4]]),dict(step_id='synthetic-xy',inputs=[ids[4]],outputs=[ids[5]]),dict(step_id='synthetic-ya',inputs=[ids[5]],outputs=[ids[1]]),
       dict(step_id='synthetic-sz',inputs=[ids[0]],outputs=[ids[6]]),dict(step_id='synthetic-zw',inputs=[ids[6]],outputs=[ids[7]]),dict(step_id='synthetic-wb',inputs=[ids[7]],outputs=[ids[2]]),steps[-1]]
 if mode=='nopath':
  ids.append('synthetic-isolated');source=ids[-1]
 else:source=ids[0]
 for label,cv,pv in [('c0p0',0,0),('c0p1',0,1),('c1p0',1,0),('c1p1',1,1)]:
  ch=[] if mode=='empty' else [{'ref':cv}];ps=[[{'pk':0,'tag':pv}],[{'pk':1,'tag':pv}]];rels=[];checks=[];arr={A[0]:ps[0],B[0]:ps[1],A[2]:ch}
  for i,p in enumerate(ps):
   fk=actual(FK,dict(parents=p,children=ch,parent_keys=['pk'],child_keys=['ref']))
   rels.append(dict(parents=p,parent_keys=['pk'],child_keys=['ref'],stdout_sha256=sha(fk),absent_policy='allowed',null_policy='withheld',max_violating_rows=1,max_withheld_rows=1))
   checks.append(dict(**mapping[i],parent_keys=['pk'],child_keys=['ref'],receipt_sha256=sha(fk[:-1])))
  par=dict(children=ch,relationships=rels,max_any_violating_rows=1,max_any_withheld_rows=1);qc[label]=bind(PAR,par)
  g=dict(datasets=[dict(dataset_id=x,kind='generated' if any(x in st['outputs'] for st in steps) else 'external',sha256=sha(canon(arr[x],False)) if x in arr else sha(x.encode())) for x in ids],steps=steps)
  gr=dict(graph=g,graph_receipt_sha256=sha(actual(DAG,g)[:-1]),row_digest_domain='utf8_sorted_json_rows_v1',dataset_rows=[dict(dataset_id=x,rows=y) for x,y in arr.items()],relationships=checks,source_dataset_id=source,target_dataset_id=A[2]);gc[label]=bind(G,gr)
 q=dict(cells=qc,row_pairs=[] if mode=='empty' else [[0,0]])
 return bind(R,dict(reference_change=bind(Q,q),graph_cells=gc,relation_mapping=mapping))
@functools.lru_cache(None)
def case(mode='diamond',pol='strict'):
 r=handoff(mode);sets=[[A],[A,B]] if pol=='strict' else [[SA],[A,SA]]
 if pol=='eight':
  g=r['request']['graph_cells']['c0p0']['request'];edges=[(a,z['step_id'],b) for z in g['graph']['steps'] for a in z['inputs'] for b in z['outputs']];sets=[edges[:4],edges[4:]]
 return dict(reference_handoff=r,policy_cells={k:policy(x['request'],sets,2,fr(1,2)) for k,x in r['request']['graph_cells'].items()})
def good(q):
 r=call(ENTRY,q);assert (r.returncode,r.stderr)==(0,b''),(r.returncode,r.stderr);v=json.loads(r.stdout)
 assert v['request_sha256']==sha(canon(q)) and len(v['cells'])==4 and not any(x in r.stdout for x in (b'synthetic-source',b'synthetic-a',b'synthetic-target',b'synthetic-join'))
 for name,cell in zip(CELLS,v['cells']):
  g=q['reference_handoff']['request']['graph_cells'][name]['request'];gr=json.loads(actual(G,g));st={tuple(x[k] for k in ('parent_dataset_id','step_id','child_dataset_id')):x['path_status'] for x in gr['transition_statuses']}
  sets=[{tuple(x[k] for k in ('parent_dataset_id','step_id','child_dataset_id')) for x in p['request']['nominations']} for p in q['policy_cells'][name]['request']['policies']]
  tally=collections.Counter()
  def visit(u,path):
   if u==g['target_dataset_id']:
    ss=[set(path)&ns for ns in sets];s=sum(bool(x) for x in ss);lo=sum(any(st[e]=='checked_pass' for e in x) for x in ss);hi=sum(any(st[e]!='checked_fail' for e in x) for x in ss);c=(1 if any(st[e]=='checked_fail' for e in path) else 0)|(2 if any(st[e]=='unreviewed' for e in path) else 0);tally[s,lo,hi,MASKS[c]]+=1;return
   for e in st:
    if e[0]==u:visit(e[2],path+[e])
  visit(g['source_dataset_id'],[])
  assert cell['cell']==name and cell['strict_path_counts']==gr['path_counts']
  assert {(x['structural_policy_count'],x['known_policy_count'],x['ceiling_policy_count'],x['graph_evidence_class']):int(x['path_count']) for x in cell['anonymous_policy_count_partition']}==dict(tally)
  k=q['policy_cells'][name]['request']['minimum_covering_policies_per_path'];lo=sum(n for (s,l,h,c),n in tally.items() if l>=k);hi=sum(n for (s,l,h,c),n in tally.items() if h>=k)
  assert (int(cell['joint_support']['known_count']),int(cell['joint_support']['evidence_ceiling_count']))==(lo,hi)
 return v
class Tests(unittest.TestCase):
 def test_equal_strict_margin(self):
  r=good(case());self.assertEqual([x['joint_support']['known_count'] for x in r['cells']],['1','1','0','0']);self.assertTrue(all(x['strict_counts_equal_to_first'] for x in r['contrasts_against_first']));self.assertEqual([x['joint_support']['disposition'] for x in r['cells']],['met','met','not_met','not_met']);self.assertEqual([x['cell_scope'] for x in r['cells']],['supplied_endpoint','cross_combination','cross_combination','supplied_endpoint'])
 def test_unchecked_conservative_ceiling(self):
  r=good(case('diamond','unchecked'));self.assertEqual([x['joint_support']['disposition'] for x in r['cells']],['withheld']*4);self.assertEqual([x['known_supported_paths'] for x in r['cells']],['0']*4)
 def test_no_path_and_empty(self):
  a=good(case('nopath'));self.assertTrue(all(x['declared_path_count']=='0' and x['joint_support']['known_fraction'] is None and x['joint_support']['disposition']=='withheld' for x in a['cells']))
  # No vacuous pass even when the actual explicit minimum fraction is zero.
  rr=handoff('nopath');q=dict(reference_handoff=rr,policy_cells={k:policy(x['request'],[[A],[A,B]],2,fr(0,1)) for k,x in rr['request']['graph_cells'].items()})
  z=good(q);self.assertTrue(all(x['joint_support']['disposition']=='withheld' and x['joint_support']['known_fraction'] is None and x['joint_support']['evidence_ceiling_fraction'] is None and x['min_path_fraction']==fr(0,1) for x in z['cells']))
  b=good(case('empty'));self.assertTrue(all(x['strict_path_counts']['unreviewed_only']=='2' and x['joint_support']['disposition']=='withheld' for x in b['cells']))
 def test_eight_actual_union_boundary(self):
  q=case('long','eight');r=good(q);self.assertTrue(all(x['declared_path_count']=='2' for x in r['cells']))
  for z in q['policy_cells'].values():self.assertEqual(len({tuple(x[k] for k in ('parent_dataset_id','step_id','child_dataset_id')) for y in z['request']['policies'] for x in y['request']['nominations']}),8)
  # Three distinct policies, shared nomination membership counted as policy
  # coverage (not independent checks); retain same exact eight-edge union.
  rr=handoff('long');gr=rr['request']['graph_cells']['c0p0']['request'];es=[(a,z['step_id'],b) for z in gr['graph']['steps'] for a in z['inputs'] for b in z['outputs']]
  sets=[es[:4],es[4:], [es[0],es[-1]]];z=dict(reference_handoff=rr,policy_cells={k:policy(x['request'],sets,2,fr(1,2)) for k,x in rr['request']['graph_cells'].items()});o=good(z);self.assertTrue(all(len(x['original_policy_dispositions'])==3 for x in o['cells']))
 def test_wrong_cell_valid_receipt_refusal(self):
  q=copy.deepcopy(case());q['policy_cells']['c0p0']=copy.deepcopy(q['policy_cells']['c1p0']);z=q['policy_cells']['c0p0'];self.assertEqual(sha(actual(I,z['request'])),z['stdout_sha256']);r=call(ENTRY,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_REFERENCE_NOMINATION"}\n'))
 def test_valid_policy_drift_and_stale(self):
  q=copy.deepcopy(case());g=q['reference_handoff']['request']['graph_cells']['c0p0']['request'];q['policy_cells']['c0p0']=policy(g,[[A],[A,B]],1,fr(0,1));self.assertEqual(sha(actual(I,q['policy_cells']['c0p0']['request'])),q['policy_cells']['c0p0']['stdout_sha256']);r=call(ENTRY,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
  q=copy.deepcopy(case());q['policy_cells']['c0p0']['request']['policies'][0]['request']['graph_receipt_sha256']=q['reference_handoff']['request']['graph_cells']['c0p0']['stdout_sha256'];r=call(ENTRY,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
  q=copy.deepcopy(case());q['reference_handoff']['stdout_sha256']='0'*64;r=call(ENTRY,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_strict_parse_and_duplicate_policy(self):
  for raw in (b'{"x":1,"x":2}',b'{"x":NaN}',b'\xff'):
   r=call(ENTRY,raw);self.assertEqual((r.returncode,r.stdout),(2,b''))
  q=copy.deepcopy(case());q['policy_cells']['c0p0']['request']['policies'][1]=q['policy_cells']['c0p0']['request']['policies'][0];r=call(ENTRY,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_pins(self):
  q=case();pins=json.loads((P/'SOURCE_PINS.json').read_text())
  for x in pins:
   with tempfile.TemporaryDirectory() as td:
    root=Path(td);marker=root/'marker'
    for rel in [r['path'] for r in pins]+[str(ENTRY.relative_to(ROOT))]:
     p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/rel).read_bytes())
    p=root/x['path'];p.write_text(f'from pathlib import Path\nPath({str(marker)!r}).write_text("activated")\n')
    r=call(root/ENTRY.relative_to(ROOT),q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists())
    p.unlink();r=call(root/ENTRY.relative_to(ROOT),q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
