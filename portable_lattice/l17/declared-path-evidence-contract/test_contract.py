import copy,hashlib,json,random,subprocess,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'path_contract.py'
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
def one(status=None):
 t=('source-secret','step-secret','target-secret');g=graph([step(t[1],t[0],t[2])],{} if status is None else {t:status});return request(g,[nom(t,fr(1,1))])
def oracle(q):
 g=q['graph_request'];a=actual(G,g);status={(x['parent_dataset_id'],x['step_id'],x['child_dataset_id']):x['path_status'] for x in a['transition_statuses']};ns=[(x['parent_dataset_id'],x['step_id'],x['child_dataset_id']) for x in q['nominations']]
 adj={}
 for t in status:adj.setdefault(t[0],[]).append(t)
 paths=[]
 def dfs(p,acc):
  if p==g['target_dataset_id']:paths.append(acc);return
  for t in adj.get(p,[]):dfs(t[2],acc+[t])
 dfs(g['source_dataset_id'],[]);total=len(paths);masks=[0]*4;struct=[0]*len(ns);anylo=anyhi=0
 for path in paths:
  kinds={status[t] for t in path};m=(1 if 'checked_fail' in kinds else 0)|(2 if 'unreviewed' in kinds else 0);masks[m]+=1
  for i,t in enumerate(ns):struct[i]+=t in path
  named={status[t] for t in path if t in ns};anylo+='checked_pass' in named;anyhi+=bool({'checked_pass','unreviewed'}&named)
 return total,masks,struct,anylo,anyhi
class Tests(unittest.TestCase):
 def check(self,q):
  r=actual(ENTRY,q);self.assertEqual(r['request_sha256'],sha(q));self.assertEqual(r['graph_receipt_sha256'],q['graph_receipt_sha256'])
  total,masks,struct,lo,hi=oracle(q);self.assertEqual(int(r['declared_path_count']),total);self.assertEqual([int(r['graph_path_counts'][k]) for k in MASKS],masks)
  self.assertEqual([int(x['structural_path_count']) for x in r['nominations']],struct)
  self.assertEqual(tuple(int(r['any_nominated_check'][k]) for k in ('known_count','evidence_ceiling_count')),(lo,hi));self.assertEqual(tuple(int(r['all_checked_pass'][k]) for k in ('known_count','evidence_ceiling_count')),(masks[0],masks[0]+masks[2]))
  def decision(a,b,threshold):
   t=Fraction(threshold['numerator'],threshold['denominator'])
   return 'withheld' if not total else 'met' if Fraction(a,total)>=t else 'not_met' if Fraction(b,total)<t else 'withheld'
  self.assertEqual(r['all_checked_pass']['disposition'],decision(masks[0],masks[0]+masks[2],q['min_all_checked_pass_fraction']))
  self.assertEqual(r['any_nominated_check']['disposition'],decision(lo,hi,q['min_any_nominated_checked_pass_fraction']))
  for i,x in enumerate(r['nominations']):
   a=struct[i] if x['check_status']=='checked_pass' else 0;b=struct[i] if x['check_status']!='checked_fail' else 0
   self.assertEqual(x['disposition'],decision(a,b,q['nominations'][i]['min_traversal_fraction']))
  return r
 def test_unknown_failure_bound(self):
  a=self.check(one());b=self.check(one('fail'));c=self.check(one('pass'))
  self.assertEqual([x['overall_disposition'] for x in (a,b,c)],['withheld','not_met','met'])
 def test_off_route_named(self):
  t=('source-secret','route','target-secret');u=('off-root','off-step','off-target');g=graph([step(t[1],t[0],t[2]),step(u[1],u[0],u[2])],{t:'pass',u:'pass'})
  r=self.check(request(g,[nom(u)]));self.assertEqual(r['nominations'][0]['check_status'],'checked_pass');self.assertEqual(r['nominations'][0]['structural_path_count'],'0');self.assertEqual(r['overall_disposition'],'not_met')
 def test_no_path(self):
  t=('source-secret','off','A');g=graph([step(t[1],t[0],t[2])],{t:'pass'});r=self.check(request(g,[nom(t)]));self.assertEqual(r['overall_disposition'],'withheld');self.assertIsNone(r['all_checked_pass']['known_fraction'])
 def test_parallel_shared_paths(self):
  ts=[('source-secret','p','A'),('A','q','B'),('A','r','C'),('B','join','target-secret'),('C','join','target-secret')];g=graph(build(ts),{t:'pass' for t in ts})
  r=self.check(request(g,[nom(ts[0],fr(1,1))]));self.assertEqual(r['any_nominated_check']['known_count'],'2');self.assertEqual(r['overall_disposition'],'met')
  r=self.check(request(g,[nom(ts[1]),nom(ts[2])]));self.assertEqual(r['any_nominated_check']['known_count'],'2')
  # Upstream and downstream nominations share at least one identical path.
  # Individual counts sum to three, union is exactly two (not three).
  r=self.check(request(g,[nom(ts[0],fr(1,1)),nom(ts[1])]))
  self.assertEqual([x['structural_path_count'] for x in r['nominations']],['2','1'])
  self.assertEqual([x['known_count'] for x in r['nominations']],['2','1'])
  self.assertEqual((r['any_nominated_check']['known_count'],r['any_nominated_check']['evidence_ceiling_count']),('2','2'))
  mixed=graph(build(ts),{t:'pass' for t in ts if t!=ts[0]})
  r=self.check(request(mixed,[nom(ts[0],fr(1,1)),nom(ts[1])]))
  self.assertEqual([x['known_count'] for x in r['nominations']],['0','1'])
  self.assertEqual([x['evidence_ceiling_count'] for x in r['nominations']],['2','1'])
  self.assertEqual((r['any_nominated_check']['known_count'],r['any_nominated_check']['evidence_ceiling_count']),('1','2'))
 def test_failed_and_unreviewed_not_ceiling(self):
  ts=[('source-secret','p','A'),('A','q','target-secret')];g=graph([step(s,p,c) for p,s,c in ts],{ts[0]:'fail'})
  r=self.check(request(g,[nom(ts[1])]));self.assertEqual(r['all_checked_pass']['evidence_ceiling_count'],'0');self.assertEqual(r['any_nominated_check']['evidence_ceiling_count'],'1');self.assertEqual(r['overall_disposition'],'not_met')
 def test_refusals(self):
  for f in [lambda q:q.update(graph_receipt_sha256='0'*64),lambda q:q['nominations'].append(q['nominations'][0]),lambda q:q['nominations'][0].update(step_id='unknown'),lambda q:q['nominations'][0].update(min_traversal_fraction=fr(0,1)),lambda q:q.update(min_all_checked_pass_fraction=fr(2,1)),lambda q:q.update(nominations=[])]:
   q=one();f(q);p=call(ENTRY,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for raw in (b'{"a":1,"a":2}',b'\xff',b'{"v":NaN}'):
   p=call(ENTRY,raw=raw);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_seeded(self):
  rng=random.Random(1707)
  for _ in range(10):
   ids=['source-secret','A','B','C','target-secret'];ts=[]
   for j in range(1,len(ids)):
    for i in range(j):
     if rng.randrange(2) or i==j-1:ts.append((ids[i],f'p{j}',ids[j]))
   checks={t:rng.choice(['pass','fail']) for t in [t for t in ts if rng.randrange(2)][:8]}
   g=graph(build(ts),checks);ns=[nom(t) for t in rng.sample(ts,min(4,len(ts)))];r=self.check(request(g,ns,fr(1,2),fr(1,2)));self.assertNotIn(b'source-secret',canon(r));self.assertNotIn(b'target-secret',canon(r))
 def test_exponential_bound(self):
  steps=[];prior=['source-secret']
  for i in range(12):
   now=[f'a{i}',f'b{i}'];steps.append(dict(step_id=f'p{i}',inputs=prior,outputs=now));prior=now
  steps.append(dict(step_id='final',inputs=prior,outputs=['target-secret']))
  g=graph(steps,{});q=request(g,[nom(('source-secret','p0','a0')),nom(('source-secret','p0','b0'))])
  r=actual(ENTRY,q);self.assertEqual(r['declared_path_count'],'4096');self.assertEqual(r['all_checked_pass']['evidence_ceiling_count'],'4096')
  self.assertEqual([x['structural_path_count'] for x in r['nominations']],['2048','2048']);self.assertEqual(r['any_nominated_check']['evidence_ceiling_count'],'4096')
 def test_pins(self):
  q=one();pins=json.loads((P/'SOURCE_PINS.json').read_text())
  for row in pins:
   with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);marker=d/'marker'
    for rel in [r['path'] for r in pins]+[str(ENTRY.relative_to(ROOT))]:
     f=d/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((ROOT/rel).read_bytes())
    (d/row['path']).write_text(f'from pathlib import Path\nPath({str(marker)!r}).write_text("activated")\n')
    p=call(d/ENTRY.relative_to(ROOT),q);self.assertEqual((p.returncode,p.stdout,p.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
