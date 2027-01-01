import copy,hashlib,json,subprocess,sys,unittest,tempfile,shutil,random
from collections import Counter
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'coverage_admission.py';L=P.parent;I=L/'inert_table.py';B=L/'multi-range-proof/multi_range.py';G=L/'proof-partition/proof_partition.py';H=L/'detached-group-admission/detached_group_admission.py'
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
def admission(b,t,selected):
 parent=selected;p=actual(B,dict(operation='prove',bundle=b,ranges=ranges(parent)))
 bq=dict(proof=p,expected_root=p['root_sha256'],header_tokens=t[0],selected_rows=[t[i+1] for i in selected])
 br=actual(B,dict(operation='verify',**bq))
 g=dict(parent_request=bq,parent_receipt_sha256=sha(br),groups=[dict(group_id='synthetic-label',ranges=ranges(selected))],residual_ranges=[]);report=actual(G,g)
 q=dict(partition_report=report,partition_receipt_sha256=sha(report),expected_root=p['root_sha256'],expected_parent_proof_sha256=sha(p),expected_parent_receipt_sha256=sha(br),expected_parent_ranges=ranges(parent),expected_residual_ranges=[],expected_group_ordinal=0,expected_group_ranges=ranges(selected),header_tokens=t[0],selected_rows=[t[i+1] for i in selected])
 r=call(H,q);assert r.returncode==0,r.stderr;return dict(request=q,stdout_sha256=hashlib.sha256(r.stdout).hexdigest())
def make(rows,groups,expected,mode='exact',overlap='forbid'):
 b,t=bundle(rows);ds=[admission(b,t,sorted(g)) for g in groups]
 return dict(deliveries=ds,expected_root=ds[0]['request']['expected_root'],expected_ranges=ranges(expected),coverage_mode=mode,overlap_policy=overlap)
class Test(unittest.TestCase):
 def check(self,q):
  p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''));self.assertNotIn(b'synthetic-label',p.stdout);return json.loads(p.stdout)
 def test_same_received_count_not_coverage(self):
  rows=[['same',-0.0]]*4
  a=self.check(make(rows,[[0],[1],[2]],[0,1,2]));b=self.check(make(rows,[[0],[0],[3]],[0,1,2]))
  self.assertTrue(a['contract_satisfied']);self.assertFalse(b['contract_satisfied']);self.assertEqual(a['counts']['received_row_occurrences'],b['counts']['received_row_occurrences']);self.assertEqual(b['counts']['missing_expected_rows'],2);self.assertEqual(b['counts']['extra_rows'],1);self.assertEqual(b['counts']['duplicate_row_occurrences'],1)
 def test_policy(self):
  rows=[['same',0]]*4;q=make(rows,[[0,1],[1,2,3]],[0,1,2]);a=self.check(q);self.assertFalse(a['contract_satisfied'])
  q['coverage_mode']='at_least';b=self.check(q);self.assertFalse(b['contract_satisfied']);q['overlap_policy']='allow';self.assertTrue(self.check(q)['contract_satisfied'])
 def test_explicit_duplicate_delivery(self):
  q=make([['same',0]]*3,[[0,1]],[0,1],overlap='allow');q['deliveries']*=2;r=self.check(q);self.assertTrue(r['contract_satisfied']);self.assertEqual(r['counts']['verified_unique_rows'],2);self.assertEqual(r['counts']['duplicate_row_occurrences'],2);self.assertEqual(r['counts']['repeated_delivery_count'],1)
 def test_refusals(self):
  q=make([['x',0],['y',1]],[[0],[1]],[0,1])
  for change in (dict(expected_ranges=[]),dict(expected_ranges=[dict(start=0,end=1),dict(start=1,end=2)]),dict(expected_root='0'*64),dict(coverage_mode='other'),dict(overlap_policy='other')):
   z=dict(q,**change);p=call(CLI,z);self.assertEqual((p.returncode,p.stdout),(2,b''))
  z=copy.deepcopy(q);z['deliveries'][0]['stdout_sha256']='0'*64;self.assertEqual(call(CLI,z).returncode,2)
 def test_seeded_independent_position_oracle(self):
  rng=random.Random(1410)
  for _ in range(8):
   n=rng.randrange(2,9);rows=[[rng.choice([True,1,1.0,None,'=x']),rng.choice([0,0.0,-0.0,''])] for i in range(n)]
   sets=[set(rng.sample(range(n),rng.randrange(1,n+1))) for j in range(rng.randrange(1,5))]
   expected=set(rng.sample(range(n),rng.randrange(1,n+1)));mode=rng.choice(['exact','at_least']);overlap=rng.choice(['allow','forbid'])
   r=self.check(make(rows,sets,expected,mode,overlap));received=Counter(x for s in sets for x in s);union=set(received)
   self.assertEqual(r['counts']['missing_expected_rows'],len(expected-union));self.assertEqual(r['counts']['extra_rows'],len(union-expected));self.assertEqual(r['counts']['duplicate_row_occurrences'],sum(received.values())-len(union))
   self.assertEqual({x['multiplicity']:x['ordinal_count'] for x in r['delivery_multiplicity_histogram']},Counter(received.values()))
   self.assertEqual(r['contract_satisfied'],expected<=union and (mode=='at_least' or union==expected) and (overlap=='allow' or all(v==1 for v in received.values())))
 def test_cross_root_and_tokens(self):
  q=make([['a',-0.0],['b',0.0]],[[0],[1]],[0,1]);z=make([['a',-0.0],['b',1] ],[[0],[1]],[0,1]);q['deliveries'][1]=z['deliveries'][1];self.assertEqual(call(CLI,q).returncode,2)
  q=make([['a',-0.0],['b',0.0]],[[0],[1]],[0,1]);q['deliveries'][0]['request']['selected_rows']=q['deliveries'][1]['request']['selected_rows'];self.assertEqual(call(CLI,q).returncode,2)
 def test_1000_row_four_deliveries(self):
  r=self.check(make([['same',0]]*1000,[list(range(i*250,(i+1)*250)) for i in range(4)],list(range(1000))))
  self.assertTrue(r['contract_satisfied']);self.assertEqual(r['counts']['verified_unique_rows'],1000);self.assertFalse(r['generated_union_proof'])
 def test_runtime_without_G_and_tamper(self):
  q=make([['x',0],['y',1]],[[0],[1]],[0,1]);deps=[I,B,H,L/'range-proof/range_proof.py']
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for p in deps:
    d=root/p.relative_to(ROOT);d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,d)
   self.assertFalse((root/G.relative_to(ROOT)).exists());self.assertEqual(json.loads(call(cli,q).stdout),self.check(q))
   for p in deps:
    d=root/p.relative_to(ROOT);b=d.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';d.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));d.unlink()
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));d.write_bytes(b)
 def test_delivery_cap_and_wire(self):
  q=make([['x',0]],[[0]],[0],overlap='allow');q['deliveries']*=5;self.assertEqual(call(CLI,q).returncode,2)
  for bad in (b'{"x":1,"x":2}',b'\xff',b' '*(4194304+2049)):
   r=call(CLI,bad);self.assertEqual((r.returncode,r.stdout),(2,b''))
if __name__=='__main__':unittest.main(verbosity=2)
