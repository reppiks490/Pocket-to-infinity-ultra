import copy,itertools,json,pathlib,random,sys,subprocess,tempfile,shutil,unittest,importlib.util
from collections import Counter
P=pathlib.Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('group',P/'group.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
def impact(before,after):
 n=len(before);children=[dict(cid=f'child{i}',ref=f'k{i}') for i in range(n)]
 def snap(groups):
  parents=[dict(k=i,pid=f'T{i}') for i in range(1,7)]
  bridges=[dict(bid=f'B{i}-{j}',k=f'k{i}',target=t) for i,g in enumerate(groups) for j,t in enumerate(g)]
  return dict(bridges=bridges,parents=parents)
 return dict(children=children,child_identity_keys=['cid'],terminal_identity_keys=['pid'],child_keys=['ref'],bridge_keys=['k'],bridge_parent_keys=['target'],parent_keys=['k'],before=snap(before),after=snap(after))
def bind(imp,group=None,pairs=None):
 c=dict(impact=imp,impact_sha256=M.C.sha(M.C.B.audit(imp)),bridge_identity_keys=['bid'])
 d=dict(explanation=c,explanation_sha256=M.C.sha(M.C.audit(c)))
 ids=[M.C.sha(M.C._key(x,imp['child_identity_keys'])[1]) for x in imp['children']]
 group=ids if group is None else group
 e=dict(delta=d,delta_sha256=M.C.sha(M.D.audit(d)),pairs=[list(x) for x in itertools.combinations(group,2)] if pairs is None else pairs)
 return dict(overlap=e,overlap_sha256=M.C.sha(M.E.audit(e)),group=group)
def fixture():return bind(impact([[1,2],[2,3],[1,3]],[[1,2],[1,3],[1,4]]))
def cli(q):return subprocess.run([sys.executable,'-I','-B',str(P/'group.py')],input=M.C.canon(q),capture_output=True)
class Tests(unittest.TestCase):
 def test_falsifier(self):
  r=M.audit(fixture());self.assertEqual(r['comparison'],'compared')
  for side,all_n in [('before',0),('after',1)]:
   t=r['snapshots'][side]['terminals']
   self.assertTrue(t['all_pairs_share_candidate']);self.assertEqual(t['all_group_shared'],all_n)
   self.assertEqual(t['pairwise_but_not_global'],not all_n)
  self.assertEqual(r['all_group_shared_delta']['terminals'],1)
 def test_seeded(self):
  rng=random.Random(20261231)
  for _ in range(50):
   n=rng.choice((3,4));sides=[ [rng.sample(range(1,7),rng.randrange(2,5)) for i in range(n)] for _ in range(2)]
   imp=impact(*sides);q=bind(imp);r=M.audit(q)
   ids=[M.C.sha(M.C._key(x,['cid'])[1]) for x in imp['children']];order=[ids.index(i) for i in sorted(ids)]
   for side,groups in zip(('before','after'),sides):
    t=r['snapshots'][side]['terminals'];sets=[set(groups[i]) for i in order];un=set.union(*sets)
    masks=Counter(sum(1<<i for i,a in enumerate(sets) if v in a) for v in un)
    self.assertEqual({x['mask']:x['count'] for x in t['occupied_masks']},masks)
    for x in t['inclusive_subsets']:
     g=[a for i,a in enumerate(sets) if x['mask']&(1<<i)]
     self.assertEqual(x['shared_count'],len(set.intersection(*g)))
 def test_withhold(self):
  q=fixture();imp=q['overlap']['delta']['explanation']['impact'];imp['after']['bridges'][0]['bid']=None
  r=M.audit(bind(imp));self.assertEqual(r['comparison'],'withheld');self.assertIsNone(r['snapshots'])
 def test_all_pairs_and_digest(self):
  q=fixture();q['overlap_sha256']='0'*64;self.assertEqual(cli(q).returncode,2)
  imp=fixture()['overlap']['delta']['explanation']['impact'];q=bind(imp)
  q=bind(imp,pairs=q['overlap']['pairs'][:2]);self.assertEqual(cli(q).returncode,2)
  q=fixture();q['group']=[q['group'][0]]*3;self.assertEqual(cli(q).returncode,2)
 def test_order(self):
  q=fixture();r=M.audit(q);q['group'].reverse()
  self.assertEqual(M.audit(q)['snapshots'],r['snapshots'])
 def test_shared_edges_and_typed(self):
  imp=impact([[1,2],[1,2],[1,2]],[[1,2],[1,2],[1,2]])
  for i in (1,2):imp['children'][i]['ref']='k0'
  for side in ('before','after'):
   imp[side]['parents'][0]['pid']=True;imp[side]['parents'][1]['pid']=1
  r=M.audit(bind(imp));self.assertEqual(r['snapshots']['before']['terminals']['all_group_shared'],2);self.assertEqual(r['snapshots']['before']['edges']['all_group_shared'],2)
 def test_marker(self):
  for rel,_,_ in M.PINS:
   with tempfile.TemporaryDirectory() as tmp:
    root=pathlib.Path(tmp);shutil.copytree(M.ROOT/'portable_lattice',root/'portable_lattice');mark=root/'marker'
    (root/rel).write_text("from pathlib import Path\nPath("+repr(str(mark))+").write_text('bad')\n")
    r=subprocess.run([sys.executable,'-I','-B',str(root/'portable_lattice/l07/group-candidate-support/group.py')],input=b'{}',capture_output=True)
    self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'');self.assertFalse(mark.exists())
 def test_cli(self):
  q=fixture();r=cli(q);self.assertEqual(r.returncode,0);self.assertEqual(r.stdout,M.C.canon(M.audit(q))+b'\n')
 def test_four_way(self):
  q=bind(impact([[1,2],[1,3],[1,4],[1,5]],[[2,3],[2,4],[3,4],[1,2]]))
  r=M.audit(q);self.assertEqual(r['pair_count'],6)
  t=r['snapshots']['before']['terminals'];self.assertEqual(t['all_group_shared'],1)
  self.assertEqual(t['multiplicity_histogram'],{'1':4,'2':0,'3':0,'4':1})
  self.assertEqual(len(t['inclusive_subsets']),15)
  self.assertEqual(r['snapshots']['after']['terminals']['all_group_shared'],0)
 def test_cap_and_transport(self):
  q=fixture();q['group'].append('a'*64);q['group'].append('b'*64);self.assertEqual(cli(q).returncode,2)
  for raw in (b'{"a":1,"a":1}',b'\xff',b'{}',b' '*(M.MAX_INPUT+1)):
   r=subprocess.run([sys.executable,'-I','-B',str(P/'group.py')],input=raw,capture_output=True)
   self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
 def test_qualified_unique_no_payload(self):
  q=fixture();imp=q['overlap']['delta']['explanation']['impact'];imp['before']['parents'][0]['secret']='PRIVATE_SYNTH'
  r=M.audit(bind(imp));self.assertNotIn('PRIVATE_SYNTH',json.dumps(r));self.assertFalse(r['actual_join_performed'])
  q=fixture();imp=q['overlap']['delta']['explanation']['impact'];imp['after']['parents'][0]['pid']=imp['after']['parents'][1]['pid']
  r=M.audit(bind(imp));self.assertEqual(r['comparison'],'withheld')
if __name__=='__main__':unittest.main()
