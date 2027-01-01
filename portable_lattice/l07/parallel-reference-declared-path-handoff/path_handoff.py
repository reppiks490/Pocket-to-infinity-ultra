"""Fixed declared graph handoff on exact supplied relational cross-combinations."""
import collections,hashlib,heapq,json,math,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=[["portable_lattice/l07/parallel-reference-change-decomposition/change_decomposition.py",11038,"f10c47ec245011bb4424bc77501f5443600749c22b0f3651667c290e60b8a95b"],["portable_lattice/l07/parallel-reference-quality-contract/parallel_contract.py",9583,"20078448f700808c1b3c82510594b53c18bfae30cffec1d0967832aa598c3daa"],["portable_lattice/l07/foreign_key_audit.py",5004,"38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17"],["portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py",10073,"dc23247642c53e2cd1565cf4dd1751e11ddaa86c0f28acb4bda10b128a535721"],["portable_lattice/l17/provenance_dag.py",8332,"ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6"]]
Q=PINS[0][0];FK=PINS[2][0];G=PINS[3][0]
CELLS=('c0p0','c0p1','c1p0','c1p1')
Q_LIMIT=4*(4*1048576+4096)+16384;G_LIMIT=524288;LIMIT=Q_LIMIT+4*G_LIMIT+8192
MASKS=('all_checked_pass','failure_only','unreviewed_only','failure_and_unreviewed')
class PinError(ValueError):pass
def need(v):
 if not v:raise ValueError('INVALID_DECLARED_PATH_HANDOFF')
def exact(v,k):need(type(v)is dict and set(v)==set(k))
def canon(v,ascii=True):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=ascii,allow_nan=False).encode('ascii' if ascii else 'utf-8')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=17 and abs(int(s))<=2**53-1);return int(s)
def real(s):need(len(s)<=128);v=float(s);need(math.isfinite(v));return v
def no(_):raise ValueError('NONFINITE')
def parse(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no)
def checked():
 held=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if any(x.is_symlink() for x in (p,*p.parents) if ROOT in (x,*x.parents)):raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  held.append((rel,b))
 return held
def call(root,path,q,limit,timeout):
 need(path in (Q,FK,G));raw=canon(q);need(len(raw)<=limit)
 z=subprocess.run([sys.executable,'-I','-B',str(root/path)],input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=timeout)
 need(z.returncode==0 and not z.stderr and len(z.stdout)<=1048576);r=parse(z.stdout);need(canon(r)+b'\n'==z.stdout);return r,z.stdout
def pin(x):need(type(x)is str and re.fullmatch('[0-9a-f]{64}',x) is not None)
def tkey(v):return tuple(v[k] for k in ('parent_dataset_id','step_id','child_dataset_id'))
def typed(v):return (type(v),v.hex() if type(v)is float else v)
def key(row,ks):
 if any(k not in row for k in ks):return 'absent',None
 if any(row[k] is None for k in ks):return 'null',None
 return 'complete',tuple(typed(row[k]) for k in ks)
def independent(parents,children,pk,ck):
 p=[key(x,pk) for x in parents];c=[key(x,ck) for x in children];pc=collections.Counter();cc=collections.Counter()
 for status,k in p:
  pc[status if status!='complete' else 'duplicate' if sum(b=='complete' and x==k for b,x in p)>1 else 'unique']+=1
 for status,k in c:
  n=sum(b=='complete' and x==k for b,x in p) if status=='complete' else 0
  cc[status if status!='complete' else 'valid' if n==1 else 'ambiguous' if n>1 else 'orphan']+=1
 return dict(parents=dict(input=len(p),**{k:pc[k] for k in ('unique','duplicate','absent','null')}),children=dict(input=len(c),**{k:cc[k] for k in ('valid','ambiguous','orphan','absent','null')}))
def strict(c):
 p,x=c['parents'],c['children']
 return ('checked_fail','checked_fk_failure',1) if p['unique']!=p['input'] or x['valid']!=x['input'] else ('unreviewed','empty_children_unqualified',2) if x['input']==0 else ('checked_pass','checked_fk_pass',0)
def q_counts(c,rel):
 x=c['children'];v=collections.Counter({'valid':x['valid'],'violated':x['orphan'],'withheld':x['ambiguous']})
 for k in ('absent','null'):v[rel[k+'_policy']]+=x[k]
 return dict(actual_valid_rows=v['valid'],violation_rows=v['violated'],withheld_rows=v['withheld'],allowed_nonapplicable_rows=v['allowed'],ambiguity=x['ambiguous'])
def topology(gr,mapped):
 g=gr['graph'];return dict(datasets=[{k:v for k,v in x.items() if k!='sha256' or x['dataset_id'] not in mapped} for x in g['datasets']],steps=g['steps'],source_dataset_id=gr['source_dataset_id'],target_dataset_id=gr['target_dataset_id'],row_digest_domain=gr['row_digest_domain'])
def bind(q,gr,mapping):
 exact(gr,('graph','graph_receipt_sha256','row_digest_domain','dataset_rows','relationships','source_dataset_id','target_dataset_id'));need(gr['row_digest_domain']=='utf8_sorted_json_rows_v1')
 child=mapping[0][2];rows={child:q['children']};rels=q['relationships'];need(len(rels)==len(mapping))
 for (p,step,c),r in zip(mapping,rels):
  need(c==child and p!=child)
  if p in rows:need(canon(rows[p])==canon(r['parents']))
  else:rows[p]=r['parents']
 need(sum(len(x) for x in rows.values())<=128)
 actual={}
 for a in gr['dataset_rows']:
  exact(a,('dataset_id','rows'));k=a['dataset_id'];need(k not in actual);actual[k]=a['rows']
 need(set(actual)==set(rows) and all(canon(rows[k])==canon(actual[k]) for k in rows))
 ds={x['dataset_id']:x for x in gr['graph']['datasets']};need(len(ds)==len(gr['graph']['datasets']) and set(rows)<=set(ds))
 need(all(ds[k]['sha256']==sha(canon(rows[k],False)) for k in rows))
 links={}
 for z in gr['relationships']:
  exact(z,('parent_dataset_id','step_id','child_dataset_id','parent_keys','child_keys','receipt_sha256'));k=tkey(z);need(k not in links);links[k]=z
 need(set(links)==set(mapping))
 for t,r in zip(mapping,rels):
  z=links[t];need(canon(z['parent_keys'])==canon(r['parent_keys']) and canon(z['child_keys'])==canon(r['child_keys']));pin(z['receipt_sha256'])
 return rows,links
def path_dp(gr,review):
 g=gr['graph'];ids={x['dataset_id'] for x in g['datasets']};s,t=gr['source_dataset_id'],gr['target_dataset_id'];need(len(ids)<=32 and len(g['steps'])<=32 and s in ids and t in ids and s!=t)
 ts={(a,z['step_id'],b) for z in g['steps'] for a in z['inputs'] for b in z['outputs']};need(len(ts)<=128 and set(review)<=ts)
 adj=collections.defaultdict(list);degree=dict.fromkeys(ids,0)
 for a,i,b in sorted(ts):adj[a].append((a,i,b));degree[b]+=1
 h=[k for k in ids if degree[k]==0];heapq.heapify(h);order=[]
 while h:
  u=heapq.heappop(h);order.append(u)
  for _,_,v in adj[u]:
   degree[v]-=1
   if degree[v]==0:heapq.heappush(h,v)
 need(len(order)==len(ids))
 state={k:collections.Counter() for k in ids};state[s][0]=1
 for u in order:
  if u==t:continue
  for triple in adj[u]:
   v=triple[2];mask=review[triple][2] if triple in review else 2
   for k,n in state[u].items():state[v][k|mask]+=n
 found=state[t];return ts,{name:str(found[i]) for i,name in enumerate(MASKS)}
def audit(v):
 exact(v,('reference_change','graph_cells','relation_mapping'));q=v['reference_change'];exact(q,('request','stdout_sha256'));pin(q['stdout_sha256']);exact(v['graph_cells'],CELLS)
 mp=v['relation_mapping'];need(type(mp)is list and 2<=len(mp)<=4);mapping=[]
 for x in mp:
  exact(x,('parent_dataset_id','step_id','child_dataset_id'));k=tkey(x);need(all(type(a)is str for a in k) and k not in mapping);mapping.append(k)
 need(len({t[2] for t in mapping})==1)
 mapped={x for p,_,c in mapping for x in (p,c)}
 cells=q['request']['cells'];bound=[];top=None
 for n in CELLS:
  p=cells[n]['request'];w=v['graph_cells'][n];exact(w,('request','stdout_sha256'));pin(w['stdout_sha256']);g=w['request'];need(len(canon(g))<=G_LIMIT)
  rows,links=bind(p,g,mapping);t=canon(topology(g,mapped))
  if top is None:top=t
  else:need(top==t)
  bound.append((p,w,g,rows,links))
 held=checked();output=[];all_q=[]
 with tempfile.TemporaryDirectory(prefix='l07-path-handoff-') as d:
  root=Path(d)
  for rel,b in held:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  qr,raw=call(root,Q,q['request'],Q_LIMIT,800);need(sha(raw)==q['stdout_sha256'] and qr['schema']=='pocket.lattice.l07.parallel_reference_change_decomposition.v1' and qr['request_sha256']==sha(canon(q['request'])) and qr['cell_order']==list(CELLS))
  need(all(qr[k] is False for k in ('actual_identity_inferred','causal_effect_inferred','repair_selected','external_completeness_verified')))
  for ci,(p,w,g,rows,links) in enumerate(bound):
   review={};qcs=[];status=[]
   for i,(tr,r) in enumerate(zip(mapping,p['relationships'])):
    a,_,b=tr;req=dict(parents=rows[a],children=rows[b],parent_keys=r['parent_keys'],child_keys=r['child_keys']);fk,raw=call(root,FK,req,1048576,120)
    need(sha(raw)==r['stdout_sha256'] and sha(raw[:-1])==links[tr]['receipt_sha256'])
    cs=independent(rows[a],rows[b],r['parent_keys'],r['child_keys']);need(canon(cs)==canon(fk['counts']))
    qc=q_counts(cs,r);qcs.append(qc);qr_rel=qr['relation_effects'][i];need(qr_rel['relationship_ordinal']==i and all(qr_rel['effects'][k]['cell_counts'][ci]==val for k,val in qc.items() if k!='ambiguity') and qr_rel['ambiguity_effect']['cell_counts'][ci]==qc['ambiguity'])
    st,detail,mask=strict(cs);review[tr]=(st,detail,mask,cs,sha(raw[:-1]))
    status.append(dict(relationship_ordinal=i,strict_path_check_status=st,strict_detail_status=detail,relational_counts=qc,parent_unique_count=cs['parents']['unique'],parent_input_count=cs['parents']['input'],child_valid_count=cs['children']['valid'],child_input_count=cs['children']['input']))
   a,raw=call(root,G,g,G_LIMIT,180);need(sha(raw)==w['stdout_sha256'] and a['schema']=='pocket.lattice.l17.relationship_path_integrity.v1' and a['input_sha256']==sha(canon(g)) and a['graph_receipt_sha256']==g['graph_receipt_sha256'] and a['source_dataset_id']==g['source_dataset_id'] and a['target_dataset_id']==g['target_dataset_id'])
   need(all(a[k] is False for k in ('graph_modified','source_truth_verified','actual_lineage_verified','raw_rows_disclosed','actual_execution_performed')))
   ts,counts=path_dp(g,review);need(a['path_counts']==counts and a['all_declared_path_count']==str(sum(int(x) for x in counts.values())) and a['transition_count']==len(ts) and a['actual_fk_receipt_count']==len(mapping) and a['content_bound_dataset_count']==len(rows))
   received={tkey(t):t for t in a['transition_statuses']};need(len(received)==len(a['transition_statuses']) and set(received)==ts)
   for t in ts:
    r=received[t];st,detail,mask,cs,receipt=review.get(t,('unreviewed','no_explicit_relationship_check',2,None,None));need(r['path_status']==st and r['detail_status']==detail and canon(r['counts'])==canon(cs) and r['receipt_sha256']==receipt)
   output.append(dict(cell=CELLS[ci],cell_scope='supplied_endpoint' if ci in (0,3) else 'cross_combination',graph_stdout_sha256=w['stdout_sha256'],relational_qualification=qr['cell_qualification'][ci],path_counts=counts,declared_path_count=a['all_declared_path_count'],unchecked_transition_count=len(ts)-len(mapping),relationships=status))
  for rel,b in held:need((root/rel).read_bytes()==b)
 return dict(schema='pocket.lattice.l07.parallel_reference_declared_path_handoff.v1',request_sha256=sha(canon(v)),reference_change_stdout_sha256=q['stdout_sha256'],cells=output,scope='Exact typed supplied relational rows and declared DAG checks in four actual literal combinations. Graph strict check differs from permissive relational budgets; unchecked transitions remain unreviewed, cross-combinations are not observed endpoints. Unmapped declared claims are literal only, not verified content.',actual_lineage_verified=False,actual_identity_inferred=False,source_truth_verified=False,causal_effect_inferred=False,route_selected=False,repair_performed=False,actual_execution_performed=False,raw_ids_emitted=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT);v=parse(raw);need(len(canon(v))<=LIMIT);out=canon(audit(v))+b'\n';need(len(out)<=262144);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,OSError,UnicodeError,subprocess.SubprocessError):print('{"error":"INVALID_DECLARED_PATH_HANDOFF"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
