import copy,hashlib,json,subprocess,sys,unittest,tempfile,shutil,random
from collections import Counter
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'column_admission.py';J=P.parent/'detached-coverage-admission/coverage_admission.py';L=P.parent;I=L/'inert_table.py';B=L/'multi-range-proof/multi_range.py';G=L/'proof-partition/proof_partition.py';H=L/'detached-group-admission/detached_group_admission.py'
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
K=L/'ordered-transport-admission/ordered_transport.py'
def wrap(q,perm):
 r=call(K,q);assert (r.returncode,r.stderr)==(0,b'');return dict(ordered_request=q,ordered_stdout_sha256=hashlib.sha256(r.stdout).hexdigest(),received_column_order=perm)
def rec(headers,rows):return actual(I,dict(operation='encode',table=dict(headers=headers,rows=rows)))
def base_rows():return [['synthetic-a',-0.0],['synthetic-b',False],['synthetic-c',0]]
def reversed_case(variant='match'):
 rows=base_rows();q=request(rows,[[1],[0,2]],[0,1,2],[0,2,1],[0,2,1]);rr=[[rows[i][1],rows[i][0]] for i in [0,2,1]]
 headers=['b','a']
 if variant=='signed':rr[0][0]=0.0;rr[2][0]=0
 elif variant=='order':rr[0],rr[1]=rr[1],rr[0]
 elif variant=='header':headers=['c','a']
 elif variant=='count':rr=rr[:-1]
 q['received']=rec(headers,rr);return wrap(q,[1,0])
def good(q):
 z=call(CLI,q);assert (z.returncode,z.stderr)==(0,b''),(z.returncode,z.stderr)
 for x in (b'synthetic-a',b'synthetic-b',b'synthetic-c',b'L14_'):assert x not in z.stdout
 return json.loads(z.stdout)
class Tests(unittest.TestCase):
 def test_explicit_permutation(self):
  r=good(reversed_case());self.assertTrue(r['explicit_column_transport_matches']);self.assertFalse(r['strict_original_transport_matches']);self.assertEqual(r['status'],'explicit_permutation_match');self.assertEqual(r['cell_counts'],{'unchanged':6,'same_type_changed':0,'type_changed':0})
  r=good(wrap(example(),[0,1]));self.assertTrue(r['strict_original_transport_matches']);self.assertEqual(r['status'],'identity_match')
 def test_typed_and_row_order(self):
  r=good(reversed_case('signed'));self.assertEqual(r['status'],'content_mismatch');self.assertEqual(r['cell_counts'],{'unchanged':4,'same_type_changed':1,'type_changed':1});self.assertEqual(r['equal_rows'],1)
  r=good(reversed_case('order'));self.assertFalse(r['explicit_column_transport_matches']);self.assertEqual(r['equal_rows'],1)
 def test_header_count_withheld(self):
  for variant,status in [('header','header_mismatch'),('count','row_count_mismatch')]:
   r=good(reversed_case(variant));self.assertEqual(r['status'],status);self.assertIsNone(r['cell_counts']);self.assertIsNone(r['equal_rows'])
 def test_coverage_withheld(self):
  q=wrap(request([['a',0],['b',1]],[[0]],[0,1],[0,1],None),[1,0]);r=good(q);self.assertEqual(r['status'],'coverage_withheld');self.assertFalse(r['codec_invoked']);self.assertIsNone(r['explicit_column_transport_matches'])
 def test_refusals(self):
  q=reversed_case()
  for f in (lambda x:x.update(ordered_stdout_sha256='0'*64),lambda x:x.update(received_column_order=[0,0]),lambda x:x.update(received_column_order=[True,0]),lambda x:x.update(received_column_order=[0]),lambda x:x['ordered_request']['received']['manifest'].update(transport_sha256='0'*64)):
   z=copy.deepcopy(q);f(z);r=call(CLI,z);self.assertEqual((r.returncode,r.stdout),(2,b''))
  for raw in (b'{"x":1,"x":2}',b'\xff',b'{"x":-0}'):
   r=call(CLI,raw);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_independent_seeded_token_oracle(self):
  rng=random.Random(14112);vals=[None,False,0,0.0,-0.0,'','α','=literal',True,1,1.0]
  for k in range(4):
   rows=[[rng.choice(vals) for _ in range(2)] for _ in range(4)]
   order=[3,1,0,2];q=request(rows,[list(range(4))],list(range(4)),order,order)
   perm=[1,0] if k%2 else [0,1];headers=[['a','b'][i] for i in perm];received=[[rows[i][j] for j in perm] for i in order];received[k][k%2]=rng.choice(vals)
   q['received']=rec(headers,received);a=good(wrap(q,perm))
   e=rec(headers,[[rows[i][j] for j in perm] for i in order])
   t1=[x.split(',') for x in e['transport'].splitlines()[1:]];t2=[x.split(',') for x in q['received']['transport'].splitlines()[1:]]
   self.assertEqual(a['explicit_column_transport_matches'],e==q['received'])
   self.assertEqual(a['cell_counts']['unchanged'],sum(x==y for b,c in zip(t1,t2) for x,y in zip(b,c)))
   self.assertEqual(a['equal_rows'],sum(x==y for x,y in zip(t1,t2)))
 def test_128_rows_64_columns(self):
  n=128;head=['h'+str(i) for i in range(64)];rows=[[i+j for j in range(64)] for i in range(n)]
  b=rec(head,rows);t=[x.split(',') for x in b['transport'].splitlines()]
  d=admission(b,t,list(range(n)));coverage=dict(deliveries=[d],expected_root=d['request']['expected_root'],expected_ranges=ranges(range(n)),coverage_mode='exact',overlap_policy='forbid')
  order=list(reversed(range(n)));perm=list(reversed(range(64)));q=dict(coverage=binding(coverage),ordered_expected_ordinals=order,received=rec([head[j] for j in perm],[[rows[i][j] for j in perm] for i in order]))
  a=good(wrap(q,perm));self.assertEqual(a['cell_counts']['unchanged'],8192);self.assertEqual(a['equal_rows'],128)
 def test_all_six_runtime_source_gates(self):
  q=reversed_case();relatives=['ordered-transport-admission/ordered_transport.py','inert_table.py','range-proof/range_proof.py','multi-range-proof/multi_range.py','detached-group-admission/detached_group_admission.py','detached-coverage-admission/coverage_admission.py']
  with tempfile.TemporaryDirectory() as td:
   root=Path(td)/'portable_lattice/l14';cli=root/P.name/CLI.name;cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for rel in relatives:
    p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(L/rel,p)
   self.assertFalse((root/'proof-partition/proof_partition.py').exists());(root/'unrelated.py').write_text('# inert unrelated source\n')
   self.assertEqual(call(cli,q).stdout,call(CLI,q).stdout)
   for rel in relatives:
    p=root/rel;b=p.read_bytes();p.write_bytes(bytes([b[0]^1])+b[1:]);r=call(cli,q);self.assertEqual((r.returncode,r.stdout),(2,b''));p.write_bytes(b)
    p.unlink();r=call(cli,q);self.assertEqual((r.returncode,r.stdout),(2,b''));p.write_bytes(b)
if __name__=='__main__':unittest.main()
