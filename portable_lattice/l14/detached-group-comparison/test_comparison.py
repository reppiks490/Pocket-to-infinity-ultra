from pathlib import Path
import copy,hashlib,json,random,shutil,subprocess,sys,tempfile,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'comparison.py';L=P.parent;I=L/'inert_table.py';B=L/'multi-range-proof/multi_range.py';G=L/'proof-partition/proof_partition.py';H=L/'detached-group-admission/detached_group_admission.py'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(v):return hashlib.sha256(canon(v)).hexdigest()
def call(p,q):
 if p==G:assert hashlib.sha256(p.read_bytes()).hexdigest()=='b5db87f570703960ffadfd07a37640b8969e09ee5f774b7aee6663db2938333d'
 return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=45)
def actual(p,q):
 r=call(p,q);assert r.returncode==0,r.stderr;return json.loads(r.stdout)
def ranges(xs):
 out=[]
 for x in sorted(xs):
  if out and out[-1]['end']==x:out[-1]['end']=x+1
  else:out.append(dict(start=x,end=x+1))
 return out
def bundle(rows):
 b=actual(I,dict(operation='encode',table=dict(headers=['a','b'],rows=rows)));t=[x.split(',') for x in b['transport'].strip().split('\n')];return b,t
def admission(b,t,parent,groups,residual,nom=0):
 p=actual(B,dict(operation='prove',bundle=b,ranges=ranges(parent)))
 bq=dict(proof=p,expected_root=p['root_sha256'],header_tokens=t[0],selected_rows=[t[i+1] for i in sorted(parent)])
 br=actual(B,dict(operation='verify',**bq))
 g=dict(parent_request=bq,parent_receipt_sha256=sha(br),groups=[dict(group_id='synthetic-label-'+str(j),ranges=ranges(x)) for j,x in enumerate(groups)],residual_ranges=ranges(residual));report=actual(G,g);selected=groups[nom]
 q=dict(partition_report=report,partition_receipt_sha256=sha(report),expected_root=p['root_sha256'],expected_parent_proof_sha256=sha(p),expected_parent_receipt_sha256=sha(br),expected_parent_ranges=ranges(parent),expected_residual_ranges=ranges(residual),expected_group_ordinal=nom,expected_group_ranges=ranges(selected),header_tokens=t[0],selected_rows=[t[i+1] for i in sorted(selected)])
 r=call(H,q);assert r.returncode==0,r.stderr;return dict(request=q,stdout_sha256=hashlib.sha256(r.stdout).hexdigest())
def make(rows,left,right,expected,lp=None,rp=None):
 b,t=bundle(rows);lp=sorted(set(left) if lp is None else set(lp));rp=sorted(set(right) if rp is None else set(rp))
 return dict(left=admission(b,t,lp,[left],sorted(set(lp)-set(left))),right=admission(b,t,rp,[right],sorted(set(rp)-set(right))),expected_relation=expected)
class Test(unittest.TestCase):
 def good(self,q):
  p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''));self.assertNotIn(b'synthetic-label',p.stdout);return json.loads(p.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def check(self,rows,l,r,expected,lp=None,rp=None):
  q=make(rows,l,r,expected,lp,rp);out=self.good(q);a,b=set(l),set(r)
  self.assertEqual(out['verified_group_counts'],dict(left=len(a),right=len(b),intersection=len(a&b),left_only=len(a-b),right_only=len(b-a),union=len(a|b),original_other_rows=len(rows)-len(a|b)))
  self.assertEqual(out['declaration_counts']['parent_intersection'],len(set(l if lp is None else lp)&set(r if rp is None else rp)))
  self.assertEqual(out['overlapping_selected_token_bytes_match'],True if a&b else None)
  self.assertFalse(out['parent_memberships_reverified']);self.assertFalse(out['source_authenticity_verified'])
  return out
 def test_duplicate_content_is_not_same_ordinal(self):
  rows=[['same',-0.0]]*5
  a=self.check(rows,[0],[4],'equal',[0,2,4],[0,2,4]);self.assertEqual(a['relation'],'disjoint');self.assertFalse(a['matches_expected_relation']);self.assertEqual(a['declaration_counts']['parent_intersection'],3)
  b=self.check(rows,[0],[0],'equal');self.assertEqual(b['relation'],'equal');self.assertTrue(b['matches_expected_relation'])
 def test_partial_and_strict_subset(self):
  rows=[[1,0],[True,-0.0],[1.0,0.0],[None,''],['x',1]]
  self.assertEqual(self.check(rows,[0,2],[2,3],'partial_overlap')['relation'],'partial_overlap')
  self.assertEqual(self.check(rows,[0],[0,1],'strict_left_subset')['relation'],'strict_left_subset')
  self.assertEqual(self.check(rows,[0,1],[0],'strict_right_subset')['relation'],'strict_right_subset')
 def test_seeded_ordinal_oracle(self):
  rng=random.Random(1409)
  for _ in range(10):
   n=rng.randrange(2,9);rows=[[rng.choice([True,1,1.0,None,'=x']),rng.choice([0,-0.0,0.0,''])] for i in range(n)]
   a=set(rng.sample(range(n),rng.randint(1,n)));b=set(rng.sample(range(n),rng.randint(1,n)))
   relation='equal' if a==b else 'disjoint' if not a&b else 'strict_left_subset' if a<b else 'strict_right_subset' if b<a else 'partial_overlap'
   self.assertTrue(self.check(rows,sorted(a),sorted(b),relation)['matches_expected_relation'])
 def test_cross_root_and_stale_digest(self):
  q=make([['x',0],['y',1]],[0],[1],'disjoint');z=make([['x',0],['y',2]],[0],[1],'disjoint');q['right']=z['right'];self.bad(q)
  q=make([['x',0],['y',1]],[0],[1],'disjoint');q['left']['stdout_sha256']='0'*64;self.bad(q)
 def test_wrong_group_and_tampered_token(self):
  q=make([['x',-0.0],['y',0.0]],[0],[1],'disjoint');z=copy.deepcopy(q);z['left']['request']['expected_group_ranges']=[dict(start=1,end=2)];self.bad(z)
  z=copy.deepcopy(q);z['left']['request']['selected_rows']=z['right']['request']['selected_rows'];self.bad(z)
  z=copy.deepcopy(q);z['expected_relation']='unknown';self.bad(z)
 def test_actual_1000_boundary(self):
  a=self.check([['x',0]]*1000,list(range(0,500)),list(range(499,1000)),'partial_overlap')
  self.assertEqual(a['verified_group_counts']['union'],1000);self.assertEqual(a['verified_group_counts']['intersection'],1)
 def test_all_runtime_gates_no_G_runtime(self):
  q=make([['x',0],['y',1]],[0],[1],'disjoint');deps=[I,B,H,L/'range-proof/range_proof.py']
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for p in deps:
    x=root/p.relative_to(ROOT);x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,x)
   self.assertFalse((root/G.relative_to(ROOT)).exists());self.assertEqual(json.loads(call(cli,q).stdout),self.good(q))
   for p in deps:
    x=root/p.relative_to(ROOT);b=x.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';x.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));x.unlink()
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));x.write_bytes(b)
 def test_wire_refusal(self):
  self.bad(b'{"left":{},"left":{}}');self.bad(b' '*(2097152+2049));self.bad(b'\xff')
if __name__=='__main__':unittest.main()
