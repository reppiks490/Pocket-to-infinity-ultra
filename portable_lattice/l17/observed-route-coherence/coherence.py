"""Fixed same-supplied-table observed-chain / declared-route coherence."""
import hashlib,json,math,os,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l07/foreign_key_audit.py', 5004, '38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'), ('portable_lattice/l07/typed-chain/typed_chain.py', 5222, '5a426c804f5c880bb1639dd5dc4667d3ddfb4229676ce3d33a21a14fadc4ecc9'), ('portable_lattice/l07/observed-chain-continuity/observed_chain_continuity.py', 7859, '2ef8daa51e697e4dfb4fe430e0b4606039ba41a1984fe0d3a4707a01070ce124'), ('portable_lattice/l17/provenance_dag.py', 8332, 'ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6'), ('portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py', 10073, 'dc23247642c53e2cd1565cf4dd1751e11ddaa86c0f28acb4bda10b128a535721'), ('portable_lattice/l17/relationship-support-bottleneck/bottleneck.py', 7320, '52b0fe7f796b212c2ebae7ff53bc83a965bc290827017ec7431963d95861abcc'), ('portable_lattice/l17/nominated-route-family/routes.py', 7633, 'f7ecb92b1ad37e9614c8c3b6e40d0ca2a8ddb56957716c25ac3185177be80a3d'), ('portable_lattice/l17/nominated-route-revalidation/revalidation.py', 9505, '600c47722a0ada84adcfa5d5cfea371a6ec22768b02567ac4d35aad875c1b577'))
K='portable_lattice/l07/observed-chain-continuity/observed_chain_continuity.py'
C='portable_lattice/l17/nominated-route-revalidation/revalidation.py'
G='portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py'
FIELDS=('child_keys','bridge_keys','bridge_parent_keys','parent_keys','child_identity_keys','bridge_identity_keys','terminal_identity_keys')
TABLES=('children','bridges','parents')
AXES=('bridge_before','bridge_after','terminal_before','terminal_after','child_fk','bridge_identity','bridge_outbound_fk','terminal_identity')
STATUS=('checked_pass','checked_fail','unreviewed')
DETAIL=('checked_fk_pass','checked_fk_failure','empty_children_unqualified','no_explicit_relationship_check')
LIMIT=3*1024*1024+8192;MAX_OUTPUT=262144
class PinError(ValueError):pass
def need(v):
 if not v:raise ValueError('INVALID_OBSERVED_ROUTE_COHERENCE')
def exact(v,keys):need(type(v) is dict and set(v)==set(keys))
def canon(v,ascii=True):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=ascii,allow_nan=False).encode('ascii' if ascii else 'utf-8','strict')
def sha(v,ascii=True):return hashlib.sha256(canon(v,ascii)).hexdigest()
def rawsha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=17);return int(s)
def real(s):v=float(s);need(math.isfinite(v));return v
def no(_):raise ValueError('INVALID_OBSERVED_ROUTE_COHERENCE')
def pin(v):return type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None
def pins():
 out=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if p.is_symlink() or p.parent.is_symlink():raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or rawsha(b)!=h:raise PinError()
  out.append((rel,b))
 return out
def run(root,entry,q,d,cap):
 need(entry in (K,C) and pin(d) and len(canon(q))<=cap)
 p=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=canon(q),capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=180)
 need(p.returncode==0 and not p.stderr and len(p.stdout)<=1048576+1 and rawsha(p.stdout)==d)
 r=json.loads(p.stdout);need(canon(r)+b'\n'==p.stdout and r['request_sha256']==sha(q));return r
def run_g(root,q,d):
 need(pin(d) and len(canon(q,False))<=524288)
 p=subprocess.run([sys.executable,'-I','-B',str(root/G)],input=canon(q,False),capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=90)
 need(p.returncode==0 and not p.stderr and len(p.stdout)<=MAX_OUTPUT+1)
 r=json.loads(p.stdout);need(canon(r)+b'\n'==p.stdout and sha(r)==d and r['input_sha256']==sha(q));return r
def edge(p,s,c):return dict(parent_dataset_id=p,step_id=s,child_dataset_id=c)
def triple(e):return tuple(e[k] for k in ('parent_dataset_id','step_id','child_dataset_id'))
def binding(k,c,b):
 exact(k,(*FIELDS,'before','after'));exact(c,('before','after'));exact(b,('child_dataset_id','bridge_dataset_id','terminal_dataset_id','terminal_bridge_step_id','bridge_child_step_id'))
 ch,br,te,st0,st1=(b[x] for x in ('child_dataset_id','bridge_dataset_id','terminal_dataset_id','terminal_bridge_step_id','bridge_child_step_id'))
 need(all(type(x) is str and x for x in (ch,br,te,st0,st1)) and len({ch,br,te})==3 and st0!=st1)
 tr=[edge(te,st0,br),edge(br,st1,ch)]
 roles={ch:'children',br:'bridges',te:'parents'};allrows=[];allrel=[];greqs=[]
 for side in ('before','after'):
  exact(k[side],TABLES)
  x=c[side];exact(x,('request','receipt_sha256'));rq=x['request'];need(rq['routes']==[tr])
  g=rq['bottleneck_request']['relationship_request'];need(g['source_dataset_id']==te and g['target_dataset_id']==ch and g['row_digest_domain']=='utf8_sorted_json_rows_v1')
  graph=g['graph'];ds={z['dataset_id']:z for z in graph['datasets']};steps={z['step_id']:z for z in graph['steps']}
  need(len(ds)==len(graph['datasets'])==3 and set(ds)==set(roles) and len(steps)==len(graph['steps'])==2 and set(steps)=={st0,st1})
  need(steps[st0]==dict(step_id=st0,inputs=[te],outputs=[br]) and steps[st1]==dict(step_id=st1,inputs=[br],outputs=[ch]))
  rows={z['dataset_id']:z['rows'] for z in g['dataset_rows']};need(len(rows)==len(g['dataset_rows'])==3 and set(rows)==set(roles) and sum(len(v) for v in rows.values())<=128)
  for i,table in roles.items():
   # Same literal canonical UTF8 row-array bytes including order and
   # finite binary64 sign, not equality of loosely decoded dict values.
   need(canon(rows[i],False)==canon(k[side][table],False) and sha(rows[i],False)==ds[i]['sha256'])
  rel={triple(z):z for z in g['relationships']};need(len(rel)==len(g['relationships'])==2 and set(rel)=={triple(z) for z in tr})
  rr=[rel[triple(z)] for z in tr]
  for z,(pk,ck) in zip(rr,((k['parent_keys'],k['bridge_parent_keys']),(k['bridge_keys'],k['child_keys']))):
   need(canon(z['parent_keys'])==canon(pk) and canon(z['child_keys'])==canon(ck) and pin(z['receipt_sha256']))
  allrows.append(rows);allrel.append(rr);greqs.append((g,rq['bottleneck_request']['relationship_receipt_sha256']))
 return allrows,allrel,greqs
def key(row,fields):
 if any(x not in row for x in fields):return 'absent',None
 if any(row[x] is None for x in fields):return 'null',None
 # Canonical scalar typed wire equality; JSON distinguishes Boolean,
 # integer, finite binary64, signed zero and literal text.
 return 'valid',tuple(canon(row[x]) for x in fields)
def tablekeys(rows,keys):return [key(x,keys) for x in rows]
def lookup(row,keys,other):
 state,k=key(row,keys)
 if state!='valid':return state,None
 found=[i for i,x in enumerate(other) if x==('valid',k)]
 return ('valid',found[0]) if len(found)==1 else ('ambiguous' if found else 'orphan',None)
def identity(row,keys,index):
 if row is None:return 'unreached',None
 state,k=key(row,keys)
 if state!='valid':return state,None
 return ('valid',k) if index.count(('valid',k))==1 else ('ambiguous',None)
def compare(a,b):return ('same' if a[1]==b[1] else 'changed') if a[0]==b[0]=='valid' else 'unavailable'
def fk(parents,children,pk,ck):
 parent=tablekeys(parents,pk);pc=Counter(s if s!='valid' else 'unique' if parent.count((s,k))==1 else 'duplicate' for s,k in parent)
 cs=[lookup(x,ck,parent)[0] for x in children];cc=Counter(cs)
 detail='checked_fk_failure' if pc['unique']!=len(parents) or cc['valid']!=len(children) else 'empty_children_unqualified' if not children else 'checked_fk_pass'
 st='checked_fail' if detail=='checked_fk_failure' else 'unreviewed' if detail=='empty_children_unqualified' else 'checked_pass'
 counts=dict(parents=dict(input=len(parents),**{k:pc[k] for k in ('unique','duplicate','absent','null')}),children=dict(input=len(children),**{k:cc[k] for k in ('valid','ambiguous','orphan','absent','null')}))
 return dict(status=st,detail=detail,counts=counts),cs
def side(k,s,kr):
 t=k[s];ch,br,pa=(t[x] for x in TABLES)
 pk=tablekeys(pa,k['parent_keys']);bk=tablekeys(br,k['bridge_keys']);bi=tablekeys(br,k['bridge_identity_keys']);ti=tablekeys(pa,k['terminal_identity_keys'])
 f0,bridge_fk=fk(pa,br,k['parent_keys'],k['bridge_parent_keys']);f1,_=fk(br,ch,k['bridge_keys'],k['child_keys'])
 reached=set();rows={};status=Counter();availability={label:Counter() for label in AXES[4:]}
 for c in ch:
  ci=key(c,k['child_identity_keys']);need(ci[0]=='valid' and ci[1] not in rows)
  bs,j=lookup(c,k['child_keys'],bk);b=br[j] if j is not None else None
  if j is not None:reached.add(j)
  ts,i=lookup(b,k['bridge_parent_keys'],pk) if b is not None else ('blocked_upstream',None)
  p=pa[i] if i is not None else None
  sig=(bs,ts,key(c,k['child_keys']),identity(b,k['bridge_identity_keys'],bi),key(b,k['bridge_parent_keys']) if b is not None else ('unreached',None),identity(p,k['terminal_identity_keys'],ti))
  rows[ci[1]]=sig;status[bs,ts]+=1
  for label,val in zip(AXES[4:],sig[2:]):availability[label][val[0]]+=1
 receipt=kr['side_receipts'][s]
 ainput={**t,**{z:k[z] for z in FIELDS[:4]}}
 need(receipt['a_input_sha256']==sha(ainput) and pin(receipt['a_stdout_sha256']))
 need(receipt['chain_status']==[dict(states=list(z),count=v) for z,v in sorted(status.items())] and receipt['availability']=={k:dict(sorted(v.items())) for k,v in availability.items()})
 terminal_valid=sum(v for (b,t),v in status.items() if t=='valid')
 return rows,dict(whole_table_checks=[f0,f1],reached_terminal_valid_count=terminal_valid,reached_terminal_unresolved_count=len(ch)-terminal_valid,distinct_reached_bridge_count=len(reached),unreached_bridge_count=len(br)-len(reached),unreached_bridge_fk_failure_count=sum(s!='valid' for i,s in enumerate(bridge_fk) if i not in reached))
def classification(checks):
 st={x['status'] for x in checks}
 return ('failure_and_unreviewed' if 'unreviewed' in st else 'failure_only') if 'checked_fail' in st else 'unreviewed_only' if 'unreviewed' in st else 'all_checked_pass'
def audit(q):
 exact(q,('chain_request','chain_stdout_sha256','route_request','route_stdout_sha256','binding'));need(len(canon(q))<=LIMIT)
 k=q['chain_request'];c=q['route_request'];rows,rels,greqs=binding(k,c,q['binding'])
 saved=pins()
 with tempfile.TemporaryDirectory(prefix='l17-observed-route-') as td:
  root=Path(td)
  for rel,data in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  kr=run(root,K,k,q['chain_stdout_sha256'],1048576);cr=run(root,C,c,q['route_stdout_sha256'],2*1024*1024+2048)
  gr=[run_g(root,g,h) for g,h in greqs]
 need(kr['schema']=='pocket.lattice.l07.observed_chain_continuity.v1' and kr['axes']==list(AXES))
 need(kr['source_pins']=={'foreign_key_audit.py':dict((p,h) for p,_,h in PINS)['portable_lattice/l07/foreign_key_audit.py'],'typed-chain/typed_chain.py':dict((p,h) for p,_,h in PINS)['portable_lattice/l07/typed-chain/typed_chain.py']})
 need(cr['schema']=='pocket.lattice.l17.nominated_route_revalidation.v1' and cr['same_typed_declared_topology'] is True and cr['same_ordered_nominated_routes'] is True and cr['nominated_route_count']==1 and len(cr['routes'])==1 and all(cr[z] is False for z in ('route_selection_performed','actual_lineage_verified','source_authenticity_verified','graph_modified','actual_execution_performed','raw_rows_disclosed')))
 need(cr['before_route_receipt_sha256']==c['before']['receipt_sha256'] and cr['after_route_receipt_sha256']==c['after']['receipt_sha256'])
 a,ar=side(k,'before',kr);b,br=side(k,'after',kr);shared=a.keys()&b.keys()
 joint=Counter((a[i][0],b[i][0],a[i][1],b[i][1],*(compare(a[i][j],b[i][j]) for j in range(2,6))) for i in shared)
 need(kr['shared_joint']==[dict(states=list(z),count=v) for z,v in sorted(joint.items())])
 need(kr['roster']==dict(before=len(a),after=len(b),shared=len(shared),removed=len(a.keys()-b.keys()),added=len(b.keys()-a.keys()),union=len(a.keys()|b.keys())) and sum(joint.values())==len(shared))
 aa,bb=ar['whole_table_checks'],br['whole_table_checks'];before,after=classification(aa),classification(bb)
 # Recompute the corresponding G receipts directly as well as C's nested
 # verification, to compare every actual whole-table FK count, not only
 # its projected route class. This repeats existing producer evidence.
 for i,(g,_) in enumerate(greqs):
  report=gr[i];checks=(aa,bb)[i];cl=(before,after)[i]
  need(report['schema']=='pocket.lattice.l17.relationship_path_integrity.v1' and report['row_digest_domain']=='utf8_sorted_json_rows_v1' and report['actual_fk_receipt_count']==2 and report['content_bound_dataset_count']==3 and report['transition_count']==2 and report['all_declared_path_count']=='1')
  need(report['source_dataset_id']==g['source_dataset_id'] and report['target_dataset_id']==g['target_dataset_id'] and report['classification']=='reachable' and all(report[z] is False for z in ('graph_modified','source_truth_verified','actual_lineage_verified','raw_rows_disclosed','actual_execution_performed')))
  need(report['path_counts']=={z:str(int(z==cl)) for z in ('all_checked_pass','failure_only','unreviewed_only','failure_and_unreviewed')})
  ds={z['dataset_id']:z['sha256'] for z in g['graph']['datasets']};need(report['content_bound_dataset_digests']==[dict(dataset_id=z,sha256=ds[z]) for z in sorted(ds)])
  expected_transitions=sorted([dict(edge(rr['parent_dataset_id'],rr['step_id'],rr['child_dataset_id']),path_status=v['status'],detail_status=v['detail'],counts=v['counts'],receipt_sha256=rr['receipt_sha256']) for rr,v in zip(rels[i],checks)],key=triple)
  need(report['transition_statuses']==expected_transitions)
 sm=Counter((x['status'],y['status']) for x,y in zip(aa,bb));dm=Counter((x['detail'],y['detail']) for x,y in zip(aa,bb));changed=sum(canon(rows[0][i],False)!=canon(rows[1][i],False) for i in rows[0]);receipt_change=sum(x['receipt_sha256']!=y['receipt_sha256'] for x,y in zip(*rels))
 # Independently reproduce complete C single-route report at this narrow
 # exact topology; whole-table FK gate differs from reached-child status.
 expected=dict(route_ordinal=0,transition_count=2,declared_dataset_count=3,both_content_bound_dataset_count=3,not_both_content_bound_dataset_count=0,dataset_digest_changes_both_bound=changed,dataset_digest_changes_not_both_bound=0,dataset_digest_labels_unchanged=3-changed,
  contract_counts=dict(same_checked=2,changed_checked=0,added_check=0,removed_check=0,neither_checked=0),transition_status_changed_count=sum(v for (x,y),v in sm.items() if x!=y),transition_detail_changed_count=sum(v for (x,y),v in dm.items() if x!=y),status_matrix={x:{y:sm[x,y] for y in STATUS} for x in STATUS},detail_matrix={x:{y:dm[x,y] for y in DETAIL} for x in DETAIL},both_checked_fk_receipt_digest_changed_count=receipt_change,evidence_class_before=before,evidence_class_after=after)
 need(cr['routes'][0]==expected)
 resolved={i:v for i,v in joint.items() if i[2:4]==('valid','valid')};changes=dict(bridge=sum(v for z,v in resolved.items() if z[5]=='changed'),terminal=sum(v for z,v in resolved.items() if z[7]=='changed'),either=sum(v for z,v in resolved.items() if 'changed' in (z[5],z[7])),both=sum(v for z,v in resolved.items() if z[5]==z[7]=='changed'))
 unavailable=dict(bridge=sum(v for z,v in resolved.items() if z[5]=='unavailable'),terminal=sum(v for z,v in resolved.items() if z[7]=='unavailable'))
 return dict(schema='pocket.lattice.l17.observed_route_coherence.v1',scope='Exact same supplied row arrays and ordered named FK checks, declared reverse lookup route and reached child-chain continuity. Whole-table failure differs from reached-child failure; no execution, source truth, inferred identity, persistence or lineage.',request_sha256=sha(q),chain_stdout_sha256=q['chain_stdout_sha256'],route_stdout_sha256=q['route_stdout_sha256'],same_exact_supplied_rows_and_contracts=True,whole_table_fk_count_receipts_exact=True,route_class_before=before,route_class_after=after,route_changed_bound_dataset_count=changed,route_status_changed_count=expected['transition_status_changed_count'],shared_child_count=len(shared),shared_both_terminal_resolved_count=sum(resolved.values()),shared_resolved_reached_identity_changes=changes,shared_resolved_identity_unavailable_counts=unavailable,shared_joint=kr['shared_joint'],sides=dict(before=ar,after=br),actual_lineage_verified=False,source_authenticity_verified=False,identity_inferred=False,actual_execution_performed=False,raw_rows_disclosed=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT)
  q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no)
  out=canon(audit(q))+b'\n';need(len(out)<=MAX_OUTPUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_OBSERVED_ROUTE_COHERENCE"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
