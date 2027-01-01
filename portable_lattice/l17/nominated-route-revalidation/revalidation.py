"""Exact same-topology nominated route evidence comparison across supplied snapshots."""
import collections,hashlib,json,math,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ('portable_lattice/l07/foreign_key_audit.py',5004,'38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'),
 ('portable_lattice/l17/provenance_dag.py',8332,'ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6'),
 ('portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py',10073,'dc23247642c53e2cd1565cf4dd1751e11ddaa86c0f28acb4bda10b128a535721'),
 ('portable_lattice/l17/relationship-support-bottleneck/bottleneck.py',7320,'52b0fe7f796b212c2ebae7ff53bc83a965bc290827017ec7431963d95861abcc'),
 ('portable_lattice/l17/nominated-route-family/routes.py',7633,'f7ecb92b1ad37e9614c8c3b6e40d0ca2a8ddb56957716c25ac3185177be80a3d'),
)
R=PINS[-1][0];G=PINS[2][0];MAX_WIRE=2*1024*1024+2048;MAX_OUTPUT=262144
STAT=('checked_pass','checked_fail','unreviewed')
DETAIL=('checked_fk_pass','checked_fk_failure','empty_children_unqualified','no_explicit_relationship_check')
CONTRACT=('same_checked','changed_checked','added_check','removed_check','neither_checked')
class PinError(ValueError):pass
def check(x):
 if not x:raise ValueError('INVALID_ROUTE_REVALIDATION')
def canon(x,ascii=True):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=ascii,allow_nan=False).encode('ascii' if ascii else 'utf-8')
def sha(x,ascii=True):return hashlib.sha256(canon(x,ascii)).hexdigest()
def pairs(x):
 d={}
 for k,v in x:check(k not in d);d[k]=v
 return d
def integer(s):check(len(s)<=17);return int(s)
def real(s):v=float(s);check(math.isfinite(v));return v
def no(_):raise ValueError('INVALID_ROUTE_REVALIDATION')
def pinned():
 out=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if p.is_symlink() or p.parent.is_symlink():raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or hashlib.sha256(b).hexdigest()!=h:raise PinError()
  out.append((rel,b))
 return out
def run(root,entry,q,pin,cap):
 check(entry in (R,G) and type(pin) is str and re.fullmatch('[0-9a-f]{64}',pin) is not None)
 raw=canon(q,False);check(len(raw)<=cap)
 p=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=90)
 check(p.returncode==0 and not p.stderr and len(p.stdout)<=MAX_OUTPUT+1)
 r=json.loads(p.stdout);check(p.stdout==canon(r)+b'\n' and sha(r)==pin and r['input_sha256']==sha(q));return r
def key(e):return tuple(e[k] for k in ('parent_dataset_id','step_id','child_dataset_id'))
def label(counts):
 return ('failure_and_unreviewed' if counts['unreviewed'] else 'failure_only') if counts['checked_fail'] else 'unreviewed_only' if counts['unreviewed'] else 'all_checked_pass'
def actual(root,q):
 check(type(q) is dict and set(q)=={'request','receipt_sha256'})
 rq=q['request'];b=run(root,R,rq,q['receipt_sha256'],1048576)
 inner=rq['bottleneck_request'];gq=inner['relationship_request'];g=run(root,G,gq,inner['relationship_receipt_sha256'],524288)
 check(b['schema']=='pocket.lattice.l17.nominated_route_family.v1' and g['schema']=='pocket.lattice.l17.relationship_path_integrity.v1')
 check(b['bottleneck_receipt_sha256']==rq['bottleneck_receipt_sha256'] and b['relationship_receipt_sha256']==inner['relationship_receipt_sha256'])
 check(b['route_selection_performed'] is False and b['graph_modified'] is False and b['actual_lineage_verified'] is False and g['actual_execution_performed'] is False)
 return rq,b,gq,g
def topology(g):
 return dict(datasets=sorted((d['dataset_id'],d['kind']) for d in g['datasets']),steps=sorted((s['step_id'],sorted(s['inputs']),sorted(s['outputs'])) for s in g['steps']))
def state(rq,b,q,g):
 graph=q['graph'];ds={d['dataset_id']:d['sha256'] for d in graph['datasets']}
 rows={d['dataset_id']:d['rows'] for d in q['dataset_rows']};actual={d['dataset_id']:d['sha256'] for d in g['content_bound_dataset_digests']}
 check(len(rows)==g['content_bound_dataset_count']==len(actual) and set(rows)==set(actual) and all(sha(v,False)==ds[i]==actual[i] for i,v in rows.items()))
 declared={(p,s['step_id'],c) for s in graph['steps'] for p in s['inputs'] for c in s['outputs']}
 sts={key(s):s for s in g['transition_statuses']};check(set(sts)==declared and len(sts)==g['transition_count'])
 rel={key(x):(tuple(x['parent_keys']),tuple(x['child_keys']),x['receipt_sha256']) for x in q['relationships']}
 for e,s in sts.items():
  check(s['path_status'] in STAT and s['detail_status'] in DETAIL)
  check((e in rel)==(s['detail_status']!='no_explicit_relationship_check'))
  if e in rel:check(rel[e][2]==s['receipt_sha256'])
  else:check(s['receipt_sha256'] is None)
 routes=[[key(z) for z in route] for route in rq['routes']]
 check(len(routes)==len(b['routes']))
 records=[]
 for i,edges in enumerate(routes):
  counts=collections.Counter(sts[e]['path_status'] for e in edges)
  expected=dict(route_ordinal=i,transition_count=len(edges),evidence_class=label(counts),transition_evidence_counts={k:counts[k] for k in STAT})
  check(expected==b['routes'][i]);records.append(expected)
 check(b['evidence_class_counts']=={k:sum(r['evidence_class']==k for r in records) for k in ('all_checked_pass','failure_only','unreviewed_only','failure_and_unreviewed')})
 return ds,rows,sts,rel,routes,records
def audit(q):
 check(type(q) is dict and set(q)=={'before','after'} and len(canon(q))<=MAX_WIRE)
 saved=pinned()
 with tempfile.TemporaryDirectory(prefix='l17-route-revalidation-') as td:
  root=Path(td)
  for rel,data in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  a,ab,ag,ar=actual(root,q['before']);b,bb,bg,br=actual(root,q['after'])
 check(topology(ag['graph'])==topology(bg['graph']) and ag['source_dataset_id']==bg['source_dataset_id'] and ag['target_dataset_id']==bg['target_dataset_id'] and canon(a['routes'])==canon(b['routes']))
 ad,aw,ast,ac,paths,ap=state(a,ab,ag,ar);bd,bw,bst,bc,bpaths,bp=state(b,bb,bg,br);check(paths==bpaths)
 reports=[]
 for i,path in enumerate(paths):
  nodes={path[0][0]}|{e[2] for e in path};both=set(aw)&set(bw)&nodes
  changed={n for n in nodes if ad[n]!=bd[n]}
  # Distinguish changed exact bound row bytes from an unbound digest
  # label. Equality is not source authenticity; no row material emitted.
  check(all((canon(aw[n],False)!=canon(bw[n],False))==(n in changed) for n in both))
  ct=collections.Counter();ss=collections.Counter();details=collections.Counter();receipt_changed=0
  for e in path:
   x,y=ac.get(e),bc.get(e)
   ct['neither_checked' if x is None and y is None else 'added_check' if x is None else 'removed_check' if y is None else 'same_checked' if x[:2]==y[:2] else 'changed_checked']+=1
   ss[ast[e]['path_status'],bst[e]['path_status']]+=1;details[ast[e]['detail_status'],bst[e]['detail_status']]+=1
   receipt_changed+=bool(x is not None and y is not None and x[2]!=y[2])
  check(sum(ct.values())==sum(ss.values())==sum(details.values())==len(path))
  reports.append(dict(route_ordinal=i,transition_count=len(path),declared_dataset_count=len(nodes),both_content_bound_dataset_count=len(both),not_both_content_bound_dataset_count=len(nodes-both),
      dataset_digest_changes_both_bound=len(changed&both),dataset_digest_changes_not_both_bound=len(changed-both),dataset_digest_labels_unchanged=len(nodes-changed),
      contract_counts={k:ct[k] for k in CONTRACT},transition_status_changed_count=sum(v for (x,y),v in ss.items() if x!=y),transition_detail_changed_count=sum(v for (x,y),v in details.items() if x!=y),
      status_matrix={x:{y:ss[x,y] for y in STAT} for x in STAT},detail_matrix={x:{y:details[x,y] for y in DETAIL} for x in DETAIL},
      both_checked_fk_receipt_digest_changed_count=receipt_changed,evidence_class_before=ap[i]['evidence_class'],evidence_class_after=bp[i]['evidence_class']))
 # Per-route dataset/transition counts overlap across nominated routes by
 # design. Do not add them as a unique affected population.
 return dict(schema='pocket.lattice.l17.nominated_route_revalidation.v1',request_sha256=sha(q),before_route_receipt_sha256=q['before']['receipt_sha256'],after_route_receipt_sha256=q['after']['receipt_sha256'],
   same_typed_declared_topology=True,same_ordered_nominated_routes=True,nominated_route_count=len(paths),routes=reports,
   scope='Exact same declared topology and nominated routes across supplied content-bound relationship checks. Changed bound row bytes vs unbound labels, contract and evidence status are distinct; no cause, actual lineage, source authenticity, route selection or execution.',
   route_selection_performed=False,actual_lineage_verified=False,source_authenticity_verified=False,graph_modified=False,actual_execution_performed=False,raw_rows_disclosed=False)
def main():
 try:
  check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
  q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=real,parse_constant=no)
  out=canon(audit(q))+b'\n';check(len(out)<=MAX_OUTPUT);sys.stdout.buffer.write(out);return 0
 except PinError:sys.stderr.write('{"error":"DEPENDENCY_MISMATCH"}\n');return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):sys.stderr.write('{"error":"INVALID_ROUTE_REVALIDATION"}\n');return 2
if __name__=='__main__':raise SystemExit(main())
