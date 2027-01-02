import hashlib,json,sys,subprocess,unittest,copy,itertools,random,collections,tempfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('routes.py')
G=ROOT/'portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py'
B=ROOT/'portable_lattice/l17/relationship-support-bottleneck/bottleneck.py'
DAG=ROOT/'portable_lattice/l17/provenance_dag.py'
FK=ROOT/'portable_lattice/l07/foreign_key_audit.py'
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(v):return hashlib.sha256(cj(v)).hexdigest()
def run(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=60)
def get(p,q):
 x=run(p,q);assert x.returncode==0 and not x.stderr,(x.returncode,x.stderr);return json.loads(x.stdout)
def step(i,ins,outs):return dict(step_id=i,inputs=ins,outputs=outs)
def edge(p,s,c):return dict(parent_dataset_id=p,step_id=s,child_dataset_id=c)
def bind(steps,paths,checks=None,rows=None):
 ids={x for s in steps for x in s['inputs']+s['outputs']}|{'R','T'}
 produced={x for s in steps for x in s['outputs']}
 rows=rows if rows is not None else {i:[{'id':1,'ref':1}] for i in ids}
 graph={'datasets':[dict(dataset_id=i,kind='generated' if i in produced else 'external',sha256=sha(rows[i])) for i in sorted(ids)],'steps':steps}
 triples=[(p,s['step_id'],c) for s in steps for p in s['inputs'] for c in s['outputs']]
 checks=triples if checks is None else checks
 rel=[]
 for p,s,c in checks:
  f=get(FK,dict(parents=rows[p],children=rows[c],parent_keys=['id'],child_keys=['ref']))
  rel.append(dict(edge(p,s,c),parent_keys=['id'],child_keys=['ref'],receipt_sha256=sha(f)))
 used={x for p,s,c in checks for x in (p,c)}
 g=dict(graph=graph,graph_receipt_sha256=sha(get(DAG,graph)),row_digest_domain='utf8_sorted_json_rows_v1',dataset_rows=[dict(dataset_id=i,rows=rows[i]) for i in sorted(used)],relationships=rel,source_dataset_id='R',target_dataset_id='T')
 b=dict(relationship_request=g,relationship_receipt_sha256=sha(get(G,g)))
 return dict(bottleneck_request=b,bottleneck_receipt_sha256=sha(get(B,b)),routes=[[edge(*e) for e in path] for path in paths])
def sample():
 steps=[step('p',['R'],['A','B','D']),step('q',['A','B'],['C']),step('r',['C','D'],['T'])]
 routes=[ [('R','p','A'),('A','q','C'),('C','r','T')], [('R','p','B'),('B','q','C'),('C','r','T')], [('R','p','D'),('D','r','T')] ]
 return steps,routes
def oracle(q):
 g=q['bottleneck_request']['relationship_request'];rows={d['dataset_id']:d['rows'] for d in g['dataset_rows']};checked={}
 for x in g['relationships']:
  p,s,c=(x[k] for k in ('parent_dataset_id','step_id','child_dataset_id'))
  def key(r,ks):
   if any(k not in r or r[k] is None for k in ks):return None
   return tuple((type(r[k]).__name__,r[k].hex() if type(r[k]) is float else r[k]) for k in ks)
  counts=collections.Counter(key(r,x['parent_keys']) for r in rows[p])
  fail=None in counts or any(n!=1 for n in counts.values()) or any((k:=key(r,x['child_keys'])) is None or counts[k]!=1 for r in rows[c])
  checked[p,s,c]='fail' if fail else 'unknown' if not rows[c] else 'pass'
 def info(path):
  edges=[tuple(e[k] for k in ('parent_dataset_id','step_id','child_dataset_id')) for e in path]
  inner={c for p,s,c in edges[:-1]};statuses=[checked.get(e,'unknown') for e in edges]
  label='failure_and_unreviewed' if 'fail' in statuses and 'unknown' in statuses else 'failure_only' if 'fail' in statuses else 'unreviewed_only' if 'unknown' in statuses else 'all_checked_pass'
  return inner,set(edges),{s for p,s,c in edges},label
 infos=[info(x) for x in q['routes']]
 def pairs(items):
  pair=list(itertools.combinations(items,2))
  sharedn=sum(bool(a[0]&b[0]) for a,b in pair);sharede=sum(bool(a[1]&b[1]) for a,b in pair);shareds=sum(bool(a[2]&b[2]) for a,b in pair)
  conflict=sum(bool(a[0]&b[0] or a[1]&b[1]) for a,b in pair)
  return dict(nominated_count=len(items),conflicting_pair_count=conflict,shared_internal_dataset_pair_count=sharedn,shared_transition_pair_count=sharede,shared_original_step_pair_count=shareds,internally_dataset_disjoint=not conflict)
 return [x[3] for x in infos],pairs(infos),pairs([x for x in infos if x[3]=='all_checked_pass']),pairs([x for x in infos if x[3] in ('all_checked_pass','unreviewed_only')])
class Test(unittest.TestCase):
 def verify(self,q):
  a=get(CLI,q);labels,allr,passr,nofail=oracle(q)
  self.assertEqual([x['evidence_class'] for x in a['routes']],labels)
  self.assertEqual(a['all_nominated'],allr)
  for label,expected in [('checked_pass',passr),('no_checked_failure',nofail)]:
   got=a[label];self.assertEqual({k:got[k] for k in expected},expected)
   if expected['internally_dataset_disjoint']:
    self.assertEqual(got['shortfall'],str(int(got['maximum_disjoint_count'])-expected['nominated_count']))
   else:self.assertIsNone(got['shortfall']);self.assertIsNone(got['attains_maximum'])
  self.assertFalse(a['route_selection_performed']);return a
 def test_equal_count_bad_or_good_witness(self):
  st,r=sample()
  a=self.verify(bind(st,r[:2]));b=self.verify(bind(st,[r[0],r[2]]))
  self.assertEqual(a['checked_pass']['maximum_disjoint_count'],'2');self.assertIsNone(a['checked_pass']['attains_maximum']);self.assertTrue(b['checked_pass']['attains_maximum'])
  self.assertEqual(b['checked_pass']['shared_original_step_pair_count'],1)
 def test_shortfall(self):
  st,r=sample();a=self.verify(bind(st,r[:1]));self.assertEqual(a['checked_pass']['shortfall'],'1')
 def test_unreviewed_subset(self):
  st,r=sample();checks=r[0];a=self.verify(bind(st,[r[0],r[2]],checks))
  self.assertEqual(a['checked_pass']['nominated_count'],1);self.assertEqual(a['no_checked_failure']['nominated_count'],2)
 def test_failed_and_unreviewed(self):
  st,r=sample();rows={i:[{'id':1,'ref':1}] for i in ('R','A','B','C','D','T')};rows['A']=[{'id':1,'ref':2}]
  a=self.verify(bind(st,[r[0],r[2]],r[0][:1],rows));self.assertEqual(a['routes'][0]['evidence_class'],'failure_and_unreviewed')
 def test_direct_and_zero_qualifying(self):
  a=self.verify(bind([step('p',['R'],['T'])],[[('R','p','T')]],[]));self.assertEqual(a['checked_pass']['nominated_count'],0);self.assertTrue(a['checked_pass']['attains_maximum']);self.assertTrue(a['no_checked_failure']['attains_maximum'])
 def test_seeded_family(self):
  st,r=sample();rng=random.Random(31);triples=list({e for x in r for e in x});triples.sort()
  for _ in range(6):
   picked=rng.sample(r,rng.randrange(1,4));checks=[e for e in triples if rng.randrange(2)]
   self.verify(bind(st,picked,checks))
 def test_eight_nominated_at_exact_bound(self):
  branch=[f'X{i}' for i in range(8)]
  st=[step('p',['R'],branch),step('q',branch,['T'])]
  paths=[[('R','p',x),(x,'q','T')] for x in branch]
  a=self.verify(bind(st,paths,[]));self.assertEqual(a['no_checked_failure']['maximum_disjoint_count'],'8')
  self.assertTrue(a['no_checked_failure']['attains_maximum']);self.assertEqual(a['no_checked_failure']['shared_original_step_pair_count'],28)
 def test_longest_valid_route_and_anonymous(self):
  ids=['R']+[f'PRIVATE{i}' for i in range(30)]+['T'];st=[step(f'S{i}',[p],[c]) for i,(p,c) in enumerate(zip(ids,ids[1:]))]
  path=[(p,f'S{i}',c) for i,(p,c) in enumerate(zip(ids,ids[1:]))]
  q=bind(st,[path],[]);a=self.verify(q)
  self.assertEqual(a['routes'][0]['transition_count'],31);self.assertNotIn('PRIVATE',str(a))
 def test_bad_routes(self):
  st,r=sample();q=bind(st,r)
  cases=[]
  for a in ([],[[]],q['routes']+[q['routes'][0]],[[edge('R','wrong','T')]],[[edge('R','p','A'),edge('D','r','T')]],[[edge('R','p','A')]]):
   z=copy.deepcopy(q);z['routes']=a;cases.append(z)
  a=copy.deepcopy(q);a['bottleneck_receipt_sha256']='0'*64;cases.append(a)
  for a in cases+[b'{"x":1,"x":2}',b'{"x":NaN}',b' '*1048577]:
   x=run(CLI,a);self.assertEqual(x.returncode,2);self.assertFalse(x.stdout)
 def test_source_marker(self):
  st,r=sample();q=bind(st,r[:1])
  with tempfile.TemporaryDirectory() as td:
   d=Path(td)
   for src in (CLI,G,B,DAG,FK):
    p=d/src.relative_to(ROOT);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,p)
   p=d/B.relative_to(ROOT);p.write_bytes(p.read_bytes()+b'\n# benign marker\n')
   x=run(d/CLI.relative_to(ROOT),q);self.assertEqual(x.returncode,2);self.assertFalse(x.stdout)
if __name__=='__main__':unittest.main()
