import copy,hashlib,json,subprocess,sys,unittest,tempfile,shutil,random
from collections import Counter
from functools import lru_cache
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'receiver_regression.py';M=P.parent/'receiver-quality-contract/quality_contract.py';C=P.parent/'explicit-column-transport-admission/column_admission.py';J=P.parent/'detached-coverage-admission/coverage_admission.py';L=P.parent;I=L/'inert_table.py';B=L/'multi-range-proof/multi_range.py';G=L/'proof-partition/proof_partition.py';H=L/'detached-group-admission/detached_group_admission.py'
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
def side(q):
 z=call(M,q);assert z.returncode==0 and not z.stderr;return dict(request=q,stdout_sha256=hashlib.sha256(z.stdout).hexdigest())
def pair(a,b):return dict(before=side(a),after=side(b))
@lru_cache(maxsize=1)
def common():return request(base_rows(),[[1],[0,2]],[0,1,2],[0,2,1],[0,2,1])
def variant(cells,headers=None,rows=None):
 original=base_rows();q=copy.deepcopy(common());rr=[[original[i][j] for j in (1,0)] for i in (0,2,1)]
 for i,j,v in cells:rr[i][j]=v
 if rows is not None:rr=rr[:rows]
 q['received']=rec(headers or ['b','a'],rr)
 return bind(wrap(q,[1,0]),rowmax=1,columns=[dict(original_column=0,max_same_type_changed=0,max_type_changed=0)])
@lru_cache(maxsize=1)
def cases():
 return {'protected-loss':pair(variant([(0,0,0.0)]),variant([(0,1,'other')])),
 'relocated':pair(variant([(0,0,0.0)]),variant([(1,0,1)])),
 'persistent':pair(variant([(0,0,0.0)]),variant([(0,0,0.0)])),
 'shape-withheld':pair(variant([]),variant([],headers=['x','a'])),
 'type-change':pair(variant([(0,0,0.0)]),variant([(0,0,False),(2,0,0)]))}
class Tests(unittest.TestCase):
 def good(self,q):
  z=call(CLI,q);self.assertEqual((z.returncode,z.stderr),(0,b''));self.assertNotIn(b'synthetic-a',z.stdout);self.assertNotIn(b'L14_',z.stdout);return json.loads(z.stdout)
 def bad(self,q):
  z=call(CLI,q);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b'',b'{"error":"INVALID_RECEIVER_REGRESSION"}\n'))
 def test_protected_loss(self):
  q=cases()['protected-loss'];r=self.good(q)
  self.assertEqual(r['request_sha256'],sha(q));self.assertEqual(r['overall_transition'],'definite_regression')
  self.assertEqual(r['budget_transitions']['protected_columns'][0],'definite_regression')
  self.assertEqual((r['coordinate_turnover']['newly_changed'],r['coordinate_turnover']['cleared'],r['coordinate_turnover']['persistently_changed']),(1,1,0))
 def test_relocated_vs_persistent(self):
  q=cases();a=self.good(q['relocated']);b=self.good(q['persistent'])
  self.assertEqual(a['before']['cell_counts'],a['after']['cell_counts']);self.assertEqual(a['after']['cell_counts'],b['after']['cell_counts'])
  self.assertEqual(a['coordinate_turnover']['newly_changed'],1);self.assertEqual(b['coordinate_turnover']['persistently_changed_same_received_token'],1)
 def test_shape_withheld(self):
  r=self.good(cases()['shape-withheld']);self.assertEqual(r['overall_transition'],'became_withheld_from_met');self.assertIsNone(r['cell_transition_matrix']);self.assertIsNone(r['coordinate_turnover'])
 def test_type_change_and_signed_zero(self):
  r=self.good(cases()['type-change']);self.assertEqual(r['cell_transition_matrix']['same_type_changed']['type_changed'],1);self.assertEqual(r['coordinate_turnover']['persistently_changed_different_received_token'],1)
 def test_direct_oracle(self):
  rows=base_rows();expected=[[rows[i][j] for j in [1,0]] for i in [0,2,1]]
  def state(x,y):return 'unchanged' if canon(x)==canon(y) else 'same_type_changed' if type(x) is type(y) else 'type_changed'
  for name,q in cases().items():
   if name=='shape-withheld':continue
   a,b=[actual(I,dict(operation='decode',**q[k]['request']['column_request']['ordered_request']['received']))['rows'] for k in ('before','after')]
   r=self.good(q);want=Counter((state(x,y),state(x,z)) for er,ar,br in zip(expected,a,b) for x,y,z in zip(er,ar,br));labels=('unchanged','same_type_changed','type_changed')
   self.assertEqual(r['cell_transition_matrix'],{u:{v:want[u,v] for v in labels} for u in labels})
 def test_refusals(self):
  q=cases()['protected-loss']
  for fn in (lambda z:z['after'].update(stdout_sha256='0'*64),lambda z:z['after']['request'].update(max_changed_cells_per_row=2),lambda z:z['after']['request']['column_request'].update(received_column_order=[0,1]),lambda z:z['after']['request']['column_request']['ordered_request'].update(ordered_expected_ordinals=[0,1,2]),lambda z:z['after']['request']['column_request']['ordered_request']['coverage'].update(stdout_sha256='0'*64)):
   x=copy.deepcopy(q);fn(x);self.bad(x)
  self.bad(b'{"before":{},"before":{}}')
 def test_actual_coverage_withheld(self):
  q=request([['a',0],['b',1]],[[0]],[0,1],[0,1],None);a=bind(wrap(q,[1,0]));r=self.good(pair(a,a))
  self.assertEqual(r['overall_transition'],'stable_withheld');self.assertIsNone(r['cell_transition_matrix'])
 def test_dependency(self):
  q=cases()['protected-loss'];deps=json.loads((P/'SOURCE_PINS.json').read_text())
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry);marker=root/'marker'
   for d in deps:
    if d['role']!='runtime':continue
    x=root/d['path'];x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d['path'],x)
   self.assertEqual(call(entry,q).returncode,0);self.assertFalse((root/G.relative_to(ROOT)).exists())
   for d in deps:
    if d['role']!='runtime':continue
    x=root/d['path'];orig=x.read_bytes();code=('open('+repr(str(marker))+').close()\n').encode();x.write_bytes(code+b' '*(len(orig)-len(code)));z=call(entry,q);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());x.write_bytes(orig)
if __name__=='__main__':unittest.main()
