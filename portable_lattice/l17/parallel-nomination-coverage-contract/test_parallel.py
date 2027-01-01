import copy,hashlib,json,random,subprocess,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'parallel_nomination.py';G4=P.parent/'declared-path-evidence-contract/path_contract.py'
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
def graph(steps,checks,source='source-secret',target='target-secret'):
 ids={source,target}|{x for s in steps for x in s['inputs']+s['outputs']};produced={x for s in steps for x in s['outputs']};used={x for (p,s,c),status in checks.items() for x in (p,c)}
 rows={i:[{'id':1,'ref':1}] for i in used};graph=dict(datasets=[dict(dataset_id=i,kind='generated' if i in produced else 'external',sha256=sha(rows[i],False) if i in rows else hashlib.sha256(i.encode()).hexdigest()) for i in sorted(ids)],steps=steps)
 links=[]
 for (p,s,c),status in checks.items():
  # A failed FK uses an explicit alternate child key (missing); it
  # does not modify other checked row arrays.
  ck=['ref'] if status=='pass' else ['missing-key']
  q=dict(parents=rows[p],children=rows[c],parent_keys=['id'],child_keys=ck)
  links.append(dict(parent_dataset_id=p,step_id=s,child_dataset_id=c,parent_keys=['id'],child_keys=ck,receipt_sha256=sha(actual(FK,q))))
 return dict(graph=graph,graph_receipt_sha256=sha(actual(DAG,graph)),row_digest_domain='utf8_sorted_json_rows_v1',dataset_rows=[dict(dataset_id=i,rows=rows[i]) for i in sorted(used)],relationships=links,source_dataset_id=source,target_dataset_id=target)
def request(g,ns,all_min=fr(1,1),any_min=fr(1,1)):
 return dict(graph_request=g,graph_receipt_sha256=sha(actual(G,g)),nominations=ns,min_all_checked_pass_fraction=all_min,min_any_nominated_checked_pass_fraction=any_min)
from collections import Counter
from functools import lru_cache
def bound(q):
 z=call(G4,q);assert z.returncode==0 and not z.stderr,z.stderr;return dict(request=q,stdout_sha256=hashlib.sha256(z.stdout).hexdigest())
def bundle(g,sets,k=1,minf=fr(1,1)):
 return dict(policies=[bound(request(g,[nom(t) for t in ns],fr(0,1),fr(1,2))) for ns in sets],minimum_covering_policies_per_path=k,min_path_fraction=minf)
T=[('source-secret','pA','A'),('source-secret','pB','B'),('A','join','target-secret'),('B','join','target-secret')]
@lru_cache(maxsize=1)
def cases():
 g=graph(build(T),{t:'pass' for t in T});u=graph(build(T),{t:'pass' for t in T if t!=T[3]});f=graph(build(T),{t:'fail' if t==T[1] else 'pass' for t in T})
 return {'same-branch':bundle(g,[[T[0]],[T[2]]]),'opposite-branches':bundle(g,[[T[0]],[T[3]]]),'withheld':bundle(u,[[T[0]],[T[3]]]),'full-failure':bundle(f,[[T[0]],[T[3]]]),'shared-nomination':bundle(g,[[T[0]],[T[0],T[2]],[T[3]]],k=2,minf=fr(1,2))}
class Tests(unittest.TestCase):
 def good(self,q):
  z=call(ENTRY,q);self.assertEqual((z.returncode,z.stderr),(0,b''));self.assertNotIn(b'source-secret',z.stdout);self.assertNotIn(b'target-secret',z.stdout);return json.loads(z.stdout)
 def bad(self,q):
  z=call(ENTRY,raw=q) if isinstance(q,bytes) else call(ENTRY,q);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b'',b'{"error":"INVALID_PARALLEL_NOMINATION"}\n'))
 def test_same_vs_opposite(self):
  q=cases();a=self.good(q['same-branch']);b=self.good(q['opposite-branches'])
  self.assertEqual(a['request_sha256'],sha(q['same-branch']))
  self.assertEqual([x['overall_disposition'] for x in a['policies']],['met','met']);self.assertEqual([x['overall_disposition'] for x in b['policies']],['met','met'])
  self.assertEqual((a['joint_support']['known_count'],b['joint_support']['known_count']),('1','2'));self.assertEqual((a['joint_support']['disposition'],b['joint_support']['disposition']),('not_met','met'));self.assertEqual(a['structurally_uncovered_paths'],'1')
 def test_unknown_and_full_fail(self):
  q=cases();a=self.good(q['withheld']);b=self.good(q['full-failure'])
  self.assertEqual((a['joint_support']['known_count'],a['joint_support']['evidence_ceiling_count'],a['joint_support']['disposition']),('1','2','withheld'))
  self.assertEqual(b['joint_support']['known_count'],'2');self.assertEqual(b['graph_path_counts']['failure_only'],'1')
 def test_shared_edge_two_policy_not_corroboration(self):
  r=self.good(cases()['shared-nomination']);self.assertEqual(r['joint_support']['known_count'],'1');self.assertEqual(r['joint_support']['disposition'],'met');self.assertFalse(r['independent_corroboration_verified'])
 def test_dense_oracle(self):
  for q in cases().values():
   g=q['policies'][0]['request']['graph_request'];a=actual(G,g);status={(x['parent_dataset_id'],x['step_id'],x['child_dataset_id']):x['path_status'] for x in a['transition_statuses']}
   sets=[{(x['parent_dataset_id'],x['step_id'],x['child_dataset_id']) for x in p['request']['nominations']} for p in q['policies']]
   paths=[]
   def dfs(u,p):
    if u==g['target_dataset_id']:paths.append(p);return
    for t in status:
     if t[0]==u:dfs(t[2],p+[t])
   dfs(g['source_dataset_id'],[]);tally=Counter()
   for p in paths:
    structural=sum(bool(set(p)&ns) for ns in sets);lo=sum(any(status[t]=='checked_pass' for t in set(p)&ns) for ns in sets);hi=sum(any(status[t]!='checked_fail' for t in set(p)&ns) for ns in sets)
    kind=(1 if any(status[t]=='checked_fail' for t in p) else 0)|(2 if any(status[t]=='unreviewed' for t in p) else 0);tally[structural,lo,hi,MASKS[kind]]+=1
   r=self.good(q);self.assertEqual({(x['structural_policy_count'],x['known_policy_count'],x['ceiling_policy_count'],x['graph_evidence_class']):int(x['path_count']) for x in r['anonymous_policy_count_partition']},dict(tally))
 def test_4096_compressed(self):
  steps=[];prior=['source-secret']
  for i in range(12):
   now=[f'a{i}',f'b{i}'];steps.append(dict(step_id=f'p{i}',inputs=prior,outputs=now));prior=now
  steps.append(dict(step_id='final',inputs=prior,outputs=['target-secret']))
  g=graph(steps,{});a=('source-secret','p0','a0');b=('source-secret','p0','b0');r=self.good(bundle(g,[[a],[b]]));self.assertEqual(r['declared_path_count'],'4096');self.assertEqual(r['joint_support']['evidence_ceiling_count'],'4096');self.assertEqual(r['joint_support']['known_count'],'0')
  # Eight distinct union nominations (4 per policy) cover every layered
  # path structurally under both policies; actual checks remain unreviewed.
  first=[a,b,('a0','p1','a1'),('b0','p1','a1')]
  second=[('a0','p1','b1'),('b0','p1','b1'),('a1','p2','a2'),('a1','p2','b2')]
  self.assertEqual(len(set(first+second)),8)
  bound8=bundle(g,[first,second],k=2)
  r=self.good(bound8);self.assertEqual(r['declared_path_count'],'4096');self.assertEqual(r['structurally_insufficient_paths'],'0')
  self.assertEqual((r['joint_support']['known_count'],r['joint_support']['evidence_ceiling_count'],r['joint_support']['disposition']),('0','4096','withheld'))
  # Ninth unique valid nomination is out of the combined source domain.
  third=[('a2','p3','a3')];self.bad(bundle(g,[first,second,third],k=2))
 def test_no_path(self):
  a=('source-secret','off','A');b=('A','later','B');g=graph(build([a,b]),{});r=self.good(bundle(g,[[a],[b]]));self.assertEqual(r['declared_path_count'],'0');self.assertEqual(r['joint_support']['disposition'],'withheld');self.assertIsNone(r['joint_support']['known_fraction'])
  zero=self.good(bundle(g,[[a],[b]],minf=fr(0,1)));self.assertEqual(zero['joint_support']['disposition'],'withheld');self.assertIsNone(zero['joint_support']['evidence_ceiling_fraction'])
 def test_refusal(self):
  q=cases()['same-branch']
  for f in (lambda x:x['policies'][0].update(stdout_sha256='0'*64),lambda x:x['policies'][1]['request'].update(graph_receipt_sha256='0'*64),lambda x:x.update(minimum_covering_policies_per_path=True),lambda x:x.update(minimum_covering_policies_per_path=3),lambda x:x.update(min_path_fraction=fr(2,1)),lambda x:x['policies'].__setitem__(1,x['policies'][0])):
   z=copy.deepcopy(q);f(z);self.bad(z)
  self.bad(b'{"policies":[],"policies":[]}')
 def test_exact_pin_refusal(self):
  q=cases()['same-branch'];pins=json.loads((P/'SOURCE_PINS.json').read_text())
  for row in pins:
   with tempfile.TemporaryDirectory() as t:
    d=Path(t);marker=d/'marker'
    for rel in [r['path'] for r in pins]+[str(ENTRY.relative_to(ROOT))]:
     f=d/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((ROOT/rel).read_bytes())
    f=d/row['path'];old=f.read_bytes();code=f"open({str(marker)!r}).close()\n".encode();f.write_bytes(code+b' '*(len(old)-len(code)))
    z=call(d/ENTRY.relative_to(ROOT),q);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists())
    f.unlink();z=call(d/ENTRY.relative_to(ROOT),q);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
