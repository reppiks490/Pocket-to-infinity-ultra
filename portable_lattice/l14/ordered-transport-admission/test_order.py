import copy,hashlib,json,subprocess,sys,unittest,tempfile,shutil,random
from collections import Counter
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'ordered_transport.py';J=P.parent/'detached-coverage-admission/coverage_admission.py';L=P.parent;I=L/'inert_table.py';B=L/'multi-range-proof/multi_range.py';G=L/'proof-partition/proof_partition.py';H=L/'detached-group-admission/detached_group_admission.py'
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
def binding(q):
 r=call(J,q);assert (r.returncode,r.stderr)==(0,b'');return dict(request=q,stdout_sha256=hashlib.sha256(r.stdout).hexdigest())
def transport(rows):return actual(I,dict(operation='encode',table=dict(headers=['a','b'],rows=rows)))
def request(rows,groups,expected,order,received,mode='exact',overlap='forbid'):
 return dict(coverage=binding(make(rows,groups,expected,mode,overlap)),ordered_expected_ordinals=order,received=None if received is None else transport([rows[i] for i in received]))
def example():return request([['private-fixture-a',-0.0],['private-fixture-b',0.0],['private-fixture-c',False]],[[1],[0,2]],[0,1,2],[0,2,1],[0,2,1])
class Test(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertNotIn(b'private-fixture',r.stdout);self.assertNotIn(b'L14_',r.stdout);return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_ORDERED_TRANSPORT"}\n'))
 def test_order_and_mask(self):
  q=example();self.assertTrue(self.good(q)['transport_matches_expected_ordered_content'])
  q['received']=transport([['private-fixture-c',False],['private-fixture-a',-0.0],['private-fixture-b',0.0]])
  r=self.good(q);self.assertTrue(r['coverage_satisfied']);self.assertTrue(r['received_codec_valid']);self.assertFalse(r['transport_matches_expected_ordered_content'])
 def test_repeated_equal(self):
  q=request([['same',-0.0]]*3,[[0],[2]],[0,2],[2,0],[0,2]);r=self.good(q);self.assertTrue(r['transport_matches_expected_ordered_content']);self.assertFalse(r['ordinal_identity_authenticated'])
 def test_withheld(self):
  q=request([['a',0],['b',1]],[[0]],[0,1],[0,1],None);r=self.good(q);self.assertFalse(r['coverage_satisfied']);self.assertFalse(r['codec_invoked']);self.assertIsNone(r['transport_matches_expected_ordered_content']);q['received']=transport([['a',0]]);self.bad(q)
 def test_at_least_extra(self):
  q=request([['a',0],['b',1],['c',2]],[[0,1],[1,2]],[0,2],[2,0],[2,0],'at_least','allow');r=self.good(q);self.assertTrue(r['transport_matches_expected_ordered_content']);self.assertEqual(r['extra_verified_rows_excluded'],1)
  q['received']=transport([['c',2],['b',1],['a',0]]);self.assertFalse(self.good(q)['transport_matches_expected_ordered_content'])
 def test_typed(self):
  rows=[[False,0],[0.0,-0.0],['=x',None],['','0']]
  q=request(rows,[[0,1,2,3]],list(range(4)),[3,0,2,1],[3,0,2,1]);self.assertTrue(self.good(q)['transport_matches_expected_ordered_content'])
  q['received']=transport([rows[3],rows[0],rows[2],[0.0,0.0]]);self.assertFalse(self.good(q)['transport_matches_expected_ordered_content'])
 def test_refusals(self):
  q=example()
  for f in [lambda x:x.update(ordered_expected_ordinals=[0,0,2]),lambda x:x.update(ordered_expected_ordinals=[0,1,9]),lambda x:x['coverage'].update(stdout_sha256='0'*64),lambda x:x['received']['manifest'].update(transport_sha256='0'*64),lambda x:x.update(extra=0),lambda x:x.update(received=None)]:
   z=copy.deepcopy(q);f(z);self.bad(z)
  self.bad(b'{"coverage":{},"coverage":{}}')
 def test_128_exact_cap(self):
  rows=[[i,False] for i in range(129)];q=request(rows,[list(range(129))],list(range(128)),list(reversed(range(128))),list(reversed(range(128))),'at_least');r=self.good(q);self.assertEqual(r['ordered_expected_rows'],128);q['ordered_expected_ordinals'].append(128);self.bad(q)
 def test_dependency_gates(self):
  q=example();deps=json.loads((P/'SOURCE_PINS.json').read_text())
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry);marker=root/'marker'
   for d in deps:
    if d['role']!='runtime':continue
    x=root/d['path'];x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d['path'],x)
   self.assertEqual(call(entry,q).returncode,0);self.assertFalse((root/G.relative_to(ROOT)).exists())
   for d in deps:
    if d['role']!='runtime':continue
    x=root/d['path'];orig=x.read_bytes();code=('open('+repr(str(marker))+').close()\n').encode();x.write_bytes(code+b' '*(len(orig)-len(code)));a=call(entry,q);self.assertEqual((a.returncode,a.stdout,a.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());x.write_bytes(orig)
if __name__=='__main__':unittest.main()
