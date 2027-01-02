from pathlib import Path
import json,hashlib,subprocess,sys
P=Path(__file__).resolve().parent;L=P.parent;D=P.parents[2];I=L/'inert_table.py';B=L/'multi-range-proof/multi_range.py';G=L/'proof-partition/proof_partition.py';H=L/'detached-group-admission/detached_group_admission.py';J=L/'detached-coverage-admission/coverage_admission.py';K=L/'ordered-transport-admission/ordered_transport.py';C=L/'explicit-column-transport-admission/column_admission.py';M=L/'receiver-quality-contract/quality_contract.py'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def run(p,q):
 if p==G:assert sha(p.read_bytes())=='b5db87f570703960ffadfd07a37640b8969e09ee5f774b7aee6663db2938333d'
 z=subprocess.run([sys.executable,'-I','-B',str(p)],input=canon(q),capture_output=True,timeout=180);assert (z.returncode,z.stderr)==(0,b'');return json.loads(z.stdout),sha(z.stdout)
def ranges(xs):
 out=[]
 for i in sorted(xs):
  if out and out[-1]['end']==i:out[-1]['end']+=1
  else:out.append(dict(start=i,end=i+1))
 return out
def part(bundle,t,headers,rows,order,received,cap=2,withhold=None,perm=None):
 perm=list(range(len(headers)-1,-1,-1)) if perm is None else perm;selected=sorted(order)
 actual_selected=selected[:-1] if withhold=='coverage' else selected
 proof,_=run(B,dict(operation='prove',bundle=bundle,ranges=ranges(actual_selected)))
 bq=dict(proof=proof,expected_root=proof['root_sha256'],header_tokens=t[0],selected_rows=[t[i+1] for i in actual_selected])
 br,_=run(B,dict(operation='verify',**bq));g=dict(parent_request=bq,parent_receipt_sha256=sha(canon(br)),groups=[dict(group_id='synthetic-group',ranges=ranges(actual_selected))],residual_ranges=[]);report,_=run(G,g)
 h=dict(partition_report=report,partition_receipt_sha256=sha(canon(report)),expected_root=proof['root_sha256'],expected_parent_proof_sha256=sha(canon(proof)),expected_parent_receipt_sha256=sha(canon(br)),expected_parent_ranges=ranges(actual_selected),expected_residual_ranges=[],expected_group_ordinal=0,expected_group_ranges=ranges(actual_selected),header_tokens=t[0],selected_rows=[t[i+1] for i in actual_selected]);_,hh=run(H,h)
 jq=dict(deliveries=[dict(request=h,stdout_sha256=hh)],expected_root=proof['root_sha256'],expected_ranges=ranges(selected),coverage_mode='exact',overlap_policy='forbid');_,jh=run(J,jq)
 rh=[headers[i] for i in perm];rr=received
 if withhold=='header':rh[0]='other'
 if withhold=='row_count':rr=rr[:-1]
 recv=None if withhold=='coverage' else run(I,dict(operation='encode',table=dict(headers=rh,rows=rr)))[0]
 k=dict(coverage=dict(request=jq,stdout_sha256=jh),ordered_expected_ordinals=order,received=recv);_,kh=run(K,k)
 c=dict(ordered_request=k,ordered_stdout_sha256=kh,received_column_order=perm);_,ch=run(C,c)
 m=dict(column_request=c,column_stdout_sha256=ch,max_changed_cells=cap,max_type_changed_cells=len(order)*len(headers),max_changed_cells_per_row=len(headers),column_limits=[dict(original_column=0,max_same_type_changed=len(order),max_type_changed=len(order))]);_,mh=run(M,m)
 return dict(request=m,stdout_sha256=mh)
import base64,collections,copy,tempfile,unittest
ENTRY=P/'quality_rollup.py'
def load(n):return json.loads((P/(n+'.json')).read_bytes())
def call(q,entry=ENTRY):return subprocess.run([sys.executable,'-I','-B',str(entry)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=240)
def decode_token(t):return json.loads(base64.urlsafe_b64decode(t[4:]+'='*(-len(t[4:])%4)))
def oracle(q):
 counts=collections.Counter();row_counts=[];columns=collections.defaultdict(collections.Counter)
 for side in q['partitions']:
  c=side['request']['column_request'];o=c['ordered_request'];j=o['coverage']['request'];order=o['ordered_expected_ordinals'];perm=c['received_column_order'];rows={}
  for d in j['deliveries']:
   a=d['request'];ids=[i for r in a['expected_group_ranges'] for i in range(r['start'],r['end'])];rows.update(zip(ids,a['selected_rows']))
  actual,_=run(I,dict(operation='decode',**o['received']))
  for ordinal,ar in zip(order,actual['rows']):
   changed=0
   for k,y in zip(perm,ar):
    x=decode_token(rows[ordinal][k]);state='unchanged' if canon(x)==canon(y) else 'same_type_changed' if type(x)is type(y) else 'type_changed'
    counts[state]+=1;columns[k][state]+=1;changed+=state!='unchanged'
   row_counts.append(changed)
 p=q['global_limits'];g=sum(row_counts)<=p['max_changed_cells'];t=counts['type_changed']<=p['max_type_changed_cells'];over=sum(x>p['max_changed_cells_per_row'] for x in row_counts);pol=[]
 for x in p['column_limits']:
  a=columns[x['original_column']]['same_type_changed'];b=columns[x['original_column']]['type_changed'];pol.append(dict(same_type_changed=a,type_changed=b,budget_pass=a<=x['max_same_type_changed'] and b<=x['max_type_changed']))
 return dict(quality_contract_satisfied=g and t and over==0 and all(x['budget_pass'] for x in pol),cell_counts={k:counts[k] for k in ('unchanged','same_type_changed','type_changed')},maximum_changed_cells_in_row=max(row_counts),rows_exceeding_budget=over,global_changed_budget_pass=g,global_type_changed_budget_pass=t,row_budget_pass=over==0,column_policy_results=pol)
def good(n):
 q=load(n);z=call(q);assert (z.returncode,z.stderr)==(0,b'');r=json.loads(z.stdout);assert r['request_sha256']==sha(canon(q)) and r['partition_stdout_sha256']==[p['stdout_sha256'] for p in q['partitions']]
 assert not any(x in z.stdout for x in (b'L14_',b'selected_rows',b'target_order',b'synthetic-group',b'expected_root'))
 if r['global_quality_evaluated']:assert r['global_quality']==oracle(q)
 return r
class Tests(unittest.TestCase):
 def test_local_pass_global_failure(self):
  r=good('global-cap');self.assertTrue(all(x['quality_contract_satisfied'] for x in r['partition_statuses']));a=r['global_quality'];self.assertFalse(a['global_changed_budget_pass']);self.assertTrue(a['row_budget_pass']);self.assertEqual(a['maximum_changed_cells_in_row'],1)
 def test_concentration(self):
  a=good('concentrated')['global_quality'];b=good('dispersed')['global_quality'];self.assertEqual(a['cell_counts'],b['cell_counts']);self.assertEqual((a['maximum_changed_cells_in_row'],b['maximum_changed_cells_in_row']),(2,1));self.assertEqual((a['row_budget_pass'],b['row_budget_pass']),(False,True))
 def test_typed(self):
  a=good('typed')['global_quality'];self.assertEqual(a['cell_counts'],dict(unchanged=6,same_type_changed=1,type_changed=1))
 def test_withheld(self):
  for n,s in [('header-withheld','header_mismatch'),('coverage-withheld','coverage_withheld')]:
   a=good(n);self.assertFalse(a['global_quality_evaluated']);self.assertIsNone(a['global_quality']);self.assertEqual(a['partition_statuses'][1]['column_admission_status'],s)
 def test_refusals(self):
  q=load('global-cap')
  for f in (lambda x:x['partitions'][1].update(stdout_sha256='0'*64),lambda x:x['target_order'].__setitem__(0,0),lambda x:x['target_order'].reverse(),lambda x:x['partitions'].__setitem__(1,x['partitions'][0]),lambda x:x['partitions'][1]['request']['column_request'].update(received_column_order=[0,1]),lambda x:x['partitions'][1]['request']['column_request']['ordered_request']['coverage']['request'].update(expected_root='0'*64),lambda x:x['global_limits']['column_limits'][0].update(original_column=1)):
   y=copy.deepcopy(q);f(y);z=call(y);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b'',b'{"error":"INVALID_DISJOINT_RECEIVER_ROLLUP"}\n'))
  for raw in (b'{"x":1,"x":2}',b'{"x":NaN}',b'\xff'):
   z=call(raw);self.assertEqual((z.returncode,z.stdout),(2,b''))
 def test_row_count_withheld(self):
  hs=['a','b'];rs=[[i,False] for i in range(4)];bundle,_=run(I,dict(operation='encode',table=dict(headers=hs,rows=rs)));t=[x.split(',') for x in bundle['transport'].strip().split('\n')];perm=[1,0];orders=[[0,1],[2,3]]
  parts=[part(bundle,t,hs,rs,o,[[rs[i][1],rs[i][0]] for i in o],cap=0,withhold=None if j==0 else 'row_count') for j,o in enumerate(orders)]
  q=dict(target_order=list(range(4)),partitions=parts,global_limits=dict(max_changed_cells=0,max_type_changed_cells=0,max_changed_cells_per_row=0,column_limits=[dict(original_column=0,max_same_type_changed=0,max_type_changed=0)]));z=call(q);self.assertEqual((z.returncode,z.stderr),(0,b''));a=json.loads(z.stdout);self.assertIsNone(a['global_quality']);self.assertEqual(a['partition_statuses'][1]['column_admission_status'],'row_count_mismatch')
 def test_exact_128x64(self):
  hs=['c'+str(i) for i in range(64)];rs=[[i]*64 for i in range(128)];bundle,_=run(I,dict(operation='encode',table=dict(headers=hs,rows=rs)));t=[x.split(',') for x in bundle['transport'].strip().split('\n')];orders=[list(range(0,64)),list(range(64,128))]
  parts=[part(bundle,t,hs,rs,o,[rs[i][::-1] for i in o],cap=0) for o in orders]
  q=dict(target_order=list(range(128)),partitions=parts,global_limits=dict(max_changed_cells=0,max_type_changed_cells=0,max_changed_cells_per_row=0,column_limits=[dict(original_column=0,max_same_type_changed=0,max_type_changed=0)]));z=call(q);self.assertEqual((z.returncode,z.stderr),(0,b''));r=json.loads(z.stdout);self.assertEqual(r['global_quality']['cell_counts'],dict(unchanged=8192,same_type_changed=0,type_changed=0));self.assertTrue(r['global_quality']['quality_contract_satisfied'])
 def test_three_four_partitions(self):
  for n in (3,4):
   hs=['a','b'];rs=[['row'+str(i),False] for i in range(2*n)]
   bundle,_=run(I,dict(operation='encode',table=dict(headers=hs,rows=rs)));t=[x.split(',') for x in bundle['transport'].strip().split('\n')]
   # Nontrivial declared order: each partition reversed and partitions in reverse.
   orders=[[2*i+1,2*i] for i in reversed(range(n))];parts=[]
   for order in orders:
    rr=[[rs[i][1],rs[i][0]] for i in order];rr[0][1]='other'
    parts.append(part(bundle,t,hs,rs,order,rr,cap=1))
   q=dict(target_order=[i for order in orders for i in order],partitions=parts,global_limits=dict(max_changed_cells=n-1,max_type_changed_cells=0,max_changed_cells_per_row=1,column_limits=[dict(original_column=0,max_same_type_changed=n,max_type_changed=0)]))
   z=call(q);self.assertEqual((z.returncode,z.stderr),(0,b''));r=json.loads(z.stdout);self.assertEqual(r['partition_count'],n);self.assertTrue(all(x['quality_contract_satisfied'] for x in r['partition_statuses']));self.assertEqual(r['global_quality'],oracle(q));self.assertEqual(r['global_quality']['cell_counts'],dict(unchanged=3*n,same_type_changed=n,type_changed=0));self.assertFalse(r['global_quality']['global_changed_budget_pass']);self.assertTrue(r['global_quality']['row_budget_pass'])
   # Each supplied M receipt remains valid, but concatenation no longer matches target order.
   y=copy.deepcopy(q);y['partitions'][0],y['partitions'][1]=y['partitions'][1],y['partitions'][0];bad=call(y);self.assertEqual((bad.returncode,bad.stdout,bad.stderr),(2,b'',b'{"error":"INVALID_DISJOINT_RECEIVER_ROLLUP"}\n'))
 def test_pins(self):
  q=load('global-cap');pins=json.loads((P/'SOURCE_PINS.json').read_text())
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);e=root/ENTRY.relative_to(D);e.parent.mkdir(parents=True);e.write_bytes(ENTRY.read_bytes());marker=root/'marker'
   original=[x for x in pins if x['role']=='runtime']
   for x in original:
    f=root/x['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((D/x['path']).read_bytes())
   self.assertEqual(call(q,e).returncode,0);self.assertFalse((root/G.relative_to(D)).exists())
   for x in original:
    f=root/x['path'];b=f.read_bytes();c=('open('+repr(str(marker))+').close()\n').encode();f.write_bytes(c+b' '*(len(b)-len(c)));z=call(q,e);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());f.unlink();z=call(q,e);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));f.write_bytes(b)
if __name__=='__main__':unittest.main()
