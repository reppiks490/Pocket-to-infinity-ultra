import copy,hashlib,json,subprocess,sys,unittest,tempfile,shutil,random
from collections import Counter
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'quality_contract.py';C=P.parent/'explicit-column-transport-admission/column_admission.py';J=P.parent/'detached-coverage-admission/coverage_admission.py';L=P.parent;I=L/'inert_table.py';B=L/'multi-range-proof/multi_range.py';G=L/'proof-partition/proof_partition.py';H=L/'detached-group-admission/detached_group_admission.py'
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
def bind(q,globalmax=6,typemax=6,rowmax=2,columns=None):
 r=call(C,q);assert (r.returncode,r.stderr)==(0,b'');return dict(column_request=q,column_stdout_sha256=hashlib.sha256(r.stdout).hexdigest(),max_changed_cells=globalmax,max_type_changed_cells=typemax,max_changed_cells_per_row=rowmax,column_limits=columns if columns is not None else [dict(original_column=0,max_same_type_changed=0,max_type_changed=0)])
def altered(which):
 rows=base_rows();q=request(rows,[[1],[0,2]],[0,1,2],[0,2,1],[0,2,1]);rr=[[rows[i][1],rows[i][0]] for i in [0,2,1]]
 if which=='protected':rr[0][1]='other'
 elif which=='unprotected':rr[0][0]=0.0
 elif which=='concentrated':rr[0]=[0.0,'other']
 elif which=='dispersed':rr[0][0]=0.0;rr[1][1]='other'
 q['received']=rec(['b','a'],rr);return bind(wrap(q,[1,0]),rowmax=1,columns=[dict(original_column=0,max_same_type_changed=1 if which in ('concentrated','dispersed') else 0,max_type_changed=0)])
class Test(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertNotIn(b'synthetic-a',r.stdout);self.assertNotIn(b'L14_',r.stdout);return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_RECEIVER_QUALITY"}\n'))
 def test_equal_global_different_column(self):
  a=self.good(altered('protected'));b=self.good(altered('unprotected'))
  self.assertEqual(a['cell_counts'],b['cell_counts']);self.assertFalse(a['quality_contract_satisfied']);self.assertTrue(b['quality_contract_satisfied'])
 def test_same_total_different_rows(self):
  a=self.good(altered('concentrated'));b=self.good(altered('dispersed'));self.assertEqual(a['cell_counts'],b['cell_counts']);self.assertFalse(a['quality_contract_satisfied']);self.assertTrue(b['quality_contract_satisfied']);self.assertEqual(a['maximum_changed_cells_in_row'],2);self.assertEqual(b['maximum_changed_cells_in_row'],1)
 def test_identity_and_typed(self):
  q=bind(wrap(example(),[0,1]),globalmax=0,typemax=0,rowmax=0);self.assertTrue(self.good(q)['quality_contract_satisfied'])
  q=bind(reversed_case('signed'),globalmax=2,typemax=1,rowmax=1,columns=[dict(original_column=1,max_same_type_changed=1,max_type_changed=1)]);self.assertTrue(self.good(q)['quality_contract_satisfied']);q['max_type_changed_cells']=0;self.assertFalse(self.good(q)['quality_contract_satisfied'])
 def test_withheld(self):
  for c in [reversed_case('header'),reversed_case('count'),wrap(request([['a',0],['b',1]],[[0]],[0,1],[0,1],None),[1,0])]:
   r=self.good(bind(c));self.assertIsNone(r['quality_contract_satisfied']);self.assertIsNone(r['column_policy_results']);self.assertFalse(r['quality_evaluated'])
 def test_refusals(self):
  q=altered('unprotected')
  for f in [lambda x:x.update(column_stdout_sha256='0'*64),lambda x:x.update(column_limits=[]),lambda x:x['column_limits'].append(copy.deepcopy(x['column_limits'][0])),lambda x:x['column_limits'][0].update(original_column=2),lambda x:x.update(max_changed_cells=True),lambda x:x.update(max_changed_cells_per_row=3),lambda x:x.update(max_type_changed_cells=-1),lambda x:x.update(extra=0)]:
   z=copy.deepcopy(q);f(z);self.bad(z)
  self.bad(b'{"column_request":{},"column_request":{}}')
 def test_independent_seeded(self):
  rng=random.Random(1414);values=[False,0,0.0,-0.0,None,'']
  for k in range(3):
   rows=[[rng.choice(values) for _ in range(2)] for _ in range(4)];q=request(rows,[list(range(4))],list(range(4)),[3,1,0,2],[3,1,0,2]);perm=[1,0];rr=[[rows[i][j] for j in perm] for i in [3,1,0,2]];expected=copy.deepcopy(rr);rr[k][0]=rng.choice(values);q['received']=rec(['b','a'],rr)
   policies=[dict(original_column=0,max_same_type_changed=k%2,max_type_changed=0),dict(original_column=1,max_same_type_changed=0,max_type_changed=k%2)]
   r=self.good(bind(wrap(q,perm),globalmax=1,typemax=k%2,rowmax=1,columns=policies));changes=[sum(canon(a)!=canon(b) for a,b in zip(x,y)) for x,y in zip(expected,rr)]
   self.assertEqual(r['maximum_changed_cells_in_row'],max(changes));self.assertEqual(r['cell_counts']['same_type_changed']+r['cell_counts']['type_changed'],sum(changes))
   # Independent typed scalar classification in each explicitly nominated original
   # column; reverse mapping is caller permutation, not header inference.
   want=[];all_type=0;all_same=0
   for policy in policies:
    j=perm.index(policy['original_column']);a=b=0
    for left,right in zip(expected,rr):
     x,y=left[j],right[j]
     if canon(x)!=canon(y):
      if type(x) is type(y):a+=1
      else:b+=1
    all_type+=b;all_same+=a
    want.append(dict(same_type_changed=a,type_changed=b,budget_pass=a<=policy['max_same_type_changed'] and b<=policy['max_type_changed']))
   self.assertEqual(r['column_policy_results'],want)
   self.assertEqual(r['cell_counts'],dict(unchanged=8-all_type-all_same,same_type_changed=all_same,type_changed=all_type))
   self.assertEqual(r['global_changed_budget_pass'],all_type+all_same<=1);self.assertEqual(r['global_type_changed_budget_pass'],all_type<=k%2)
   self.assertEqual(r['row_budget_pass'],all(v<=1 for v in changes));self.assertEqual(r['rows_exceeding_budget'],sum(v>1 for v in changes))
   self.assertEqual(r['quality_contract_satisfied'],all_type+all_same<=1 and all_type<=k%2 and all(v<=1 for v in changes) and all(x['budget_pass'] for x in want))
 def test_maximum(self):
  n=128;head=['h'+str(i) for i in range(64)];rows=[[i+j for j in range(64)] for i in range(n)];b=rec(head,rows);t=[x.split(',') for x in b['transport'].splitlines()];d=admission(b,t,list(range(n)));coverage=dict(deliveries=[d],expected_root=d['request']['expected_root'],expected_ranges=ranges(range(n)),coverage_mode='exact',overlap_policy='forbid');order=list(range(n));perm=list(reversed(range(64)));q=dict(coverage=binding(coverage),ordered_expected_ordinals=order,received=rec([head[j] for j in perm],[[rows[i][j] for j in perm] for i in order]))
  r=self.good(bind(wrap(q,perm),globalmax=8192,typemax=8192,rowmax=64,columns=[dict(original_column=63,max_same_type_changed=128,max_type_changed=128)]));self.assertEqual(r['cell_counts']['unchanged'],8192)
 def test_dependency(self):
  q=altered('protected');deps=json.loads((P/'SOURCE_PINS.json').read_text())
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
