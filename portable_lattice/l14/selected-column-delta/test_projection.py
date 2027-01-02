import copy,json,pathlib,random,sys,subprocess,tempfile,shutil,unittest,importlib.util
from collections import Counter
P=pathlib.Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('projection',P/'projection.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
B=M.E.B;A=B._dependency(check_disk=True);I=A._dependency(check_disk=True)
def ranges(ids):
 out=[]
 for i in sorted(ids):
  if out and out[-1]['end']==i:out[-1]['end']+=1
  else:out.append(dict(start=i,end=i+1))
 return out
def side(t,ids):
 bundle=I.encode(t);tokens=[x.split(',') for x in bundle['transport'][:-1].split('\n')]
 proof=B.prove(bundle,ranges(ids))
 r=dict(proof=proof,expected_root=proof['root_sha256'],header_tokens=tokens[0],selected_rows=[tokens[i+1] for i in sorted(ids)])
 return dict(request=r,receipt_sha256=M.E.digest(B.verify(proof,r['expected_root'],r['header_tokens'],r['selected_rows'])))
def bind(t,u,pairs,cols):
 q=dict(left=side(t,[a for a,b in pairs]),right=side(u,[b for a,b in pairs]),pairs=[dict(left_index=a,right_index=b) for a,b in pairs])
 return dict(comparison=q,comparison_sha256=M.E.digest(M.E.audit(q)),columns=[dict(index=i,header_token_sha256=M.E.digest(q['left']['request']['header_tokens'][i])) for i in cols])
def fixture():
 t=dict(headers=['x','y','flag'],rows=[[1,2,True],[3,4,False],[0,0,True]])
 u=dict(headers=t['headers'],rows=[[1,9,True],[8,4,False],[0,0,False]])
 return bind(t,u,[(0,0),(1,1)],[0])
def cli(q):return subprocess.run([sys.executable,'-I','-B',str(P/'projection.py')],input=M.E.canon(q),capture_output=True)
def typed(v):return type(v),v.hex() if type(v) is float else v
class Tests(unittest.TestCase):
 def test_falsifier(self):
  r=M.audit(fixture());self.assertEqual(r['row_classes'],{'neither_changed':0,'projection_only_changed':1,'complement_only_changed':1,'both_changed':0})
  self.assertEqual(r['pairs'][0]['projection_counts']['unchanged'],1)
  self.assertEqual(r['pairs'][1]['projection_counts']['same_type_changed'],1)
  self.assertTrue(r['pairs'][0]['projection_equal']);self.assertFalse(r['pairs'][1]['projection_equal'])
  self.assertFalse(r['new_merkle_root_created'])
 def test_oracle(self):
  rng=random.Random(20261231);values=[None,'',True,False,1,1.0,-0.0,0.0,'=literal','é']
  for _ in range(30):
   t=dict(headers=['a','b','c','d'],rows=[[rng.choice(values) for i in range(4)] for j in range(4)])
   u=copy.deepcopy(t);rng.shuffle(u['rows']);u['rows'].append(['hidden',1,2,3]);pairs=list(zip(range(4),rng.sample(range(4),4)));cols=rng.sample(range(4),rng.randrange(1,5))
   r=M.audit(bind(t,u,pairs,cols))
   for p,(a,b) in zip(r['pairs'],pairs):
    cnt=Counter()
    for j in cols:
     x,z=typed(t['rows'][a][j]),typed(u['rows'][b][j]);cnt['unchanged' if x==z else 'same_type_changed' if x[0]==z[0] else 'type_changed']+=1
    self.assertEqual(p['projection_counts'],{k:cnt[k] for k in ('unchanged','same_type_changed','type_changed')})
 def test_types_and_order(self):
  t=dict(headers=['a','b','c'],rows=[[-0.0,True,None]])
  u=dict(headers=t['headers'],rows=[[0.0,1,'']])
  q=bind(t,u,[(0,0)],[2,0,1]);r=M.audit(q);self.assertEqual(r['pairs'][0]['projection_counts'],dict(unchanged=0,same_type_changed=1,type_changed=2))
  q['columns'].reverse();x=M.audit(q)
  self.assertNotEqual(r['projection_spec_sha256'],x['projection_spec_sha256']);self.assertNotEqual(r['pairs'][0]['left_projected_content_sha256'],x['pairs'][0]['left_projected_content_sha256'])
  self.assertEqual(x['pairs'][0]['complement_counts'],dict(unchanged=0,same_type_changed=0,type_changed=0))
 def test_refusal(self):
  for mut in (lambda q:q.update(comparison_sha256='0'*64),lambda q:q['columns'][0].update(index=True),lambda q:q['columns'][0].update(index=99),lambda q:q['columns'][0].update(header_token_sha256='0'*64),lambda q:q['columns'].append(q['columns'][0]),lambda q:q.update(columns=[])):
   q=fixture();mut(q);r=cli(q);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
 def test_hidden_equal(self):
  t=dict(headers=['x'],rows=[[1],[2]]);u=dict(headers=['x'],rows=[[1],[3]])
  r=M.audit(bind(t,u,[(0,0)],[0]));self.assertTrue(r['pairs'][0]['projection_equal']);self.assertFalse(r['full_table_comparison_performed'])
 def test_markers(self):
  for rel,_,_ in M.PINS:
   with tempfile.TemporaryDirectory() as tmp:
    root=pathlib.Path(tmp);shutil.copytree(M.ROOT/'portable_lattice',root/'portable_lattice');mark=root/'marker'
    (root/rel).write_text("from pathlib import Path\nPath("+repr(str(mark))+").write_text('bad')\n")
    r=subprocess.run([sys.executable,'-I','-B',str(root/'portable_lattice/l14/selected-column-delta/projection.py')],input=b'{}',capture_output=True)
    self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'');self.assertFalse(mark.exists())
 def test_cli(self):
  q=fixture();r=cli(q);self.assertEqual(r.returncode,0);self.assertEqual(r.stdout,M.E.canon(M.audit(q))+b'\n');self.assertNotIn(b'L14_',r.stdout)
 def test_cap(self):
  t=dict(headers=[f'c{i}' for i in range(64)],rows=[[0]*64 for _ in range(128)])
  u=copy.deepcopy(t);u['rows'][0][0]=1
  q=bind(t,u,[(i,i) for i in range(128)],list(range(64)));r=M.audit(q)
  self.assertEqual(r['projected_column_count'],64);self.assertEqual(r['paired_rows'],128);self.assertEqual(r['projected_counts']['same_type_changed'],1)
  q['columns'].append(q['columns'][0]);self.assertEqual(cli(q).returncode,2)
 def test_transport(self):
  for raw in (b'{"x":1,"x":2}',b'\xff',b'{}',b' '*(M.MAX_WIRE+1)):
   r=subprocess.run([sys.executable,'-I','-B',str(P/'projection.py')],input=raw,capture_output=True)
   self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
 def test_digests_independent(self):
  import hashlib,base64
  q=fixture();r=M.audit(q);p=r['pairs'][1]
  def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
  def sha(v):return hashlib.sha256(canonical(v)).hexdigest()
  def token(v):return 'L14_'+base64.urlsafe_b64encode(canonical(v)).decode().rstrip('=')
  spec=sha(dict(domain='L14-V3-F-projection-spec-v1',header_sha256=r['header_sha256'],columns=q['columns']))
  self.assertEqual(r['projection_spec_sha256'],spec)
  self.assertEqual(p['left_projected_content_sha256'],sha(dict(domain='L14-V3-F-projected-content-v1',projection_spec_sha256=spec,tokens=[token(3)])))
  context=dict(left_root_sha256=r['left_root_sha256'],right_root_sha256=r['right_root_sha256'],left_receipt_sha256=r['left_receipt_sha256'],right_receipt_sha256=r['right_receipt_sha256'],left_index=1,right_index=1,projection_spec_sha256=spec)
  changes=[dict(column_index=0,left_kind='integer',right_kind='integer',left_token_sha256=sha(token(3)),right_token_sha256=sha(token(8)))]
  self.assertEqual(p['projected_cell_change_sha256'],sha(dict(domain='L14-V3-F-projected-cell-change-v1',context=context,changes=changes)))
 def test_both_changed(self):
  t=dict(headers=['x','y'],rows=[[True,None]])
  u=dict(headers=t['headers'],rows=[[1,'']])
  r=M.audit(bind(t,u,[(0,0)],[0]));self.assertEqual(r['row_classes']['both_changed'],1)
  self.assertEqual(r['projected_counts']['type_changed'],1);self.assertEqual(r['complement_counts']['type_changed'],1)
if __name__=='__main__':unittest.main()
