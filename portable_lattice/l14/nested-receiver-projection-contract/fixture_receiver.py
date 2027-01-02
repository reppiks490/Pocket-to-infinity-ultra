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
