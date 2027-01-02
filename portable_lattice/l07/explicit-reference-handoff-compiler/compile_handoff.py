"""Fixed local synthetic receipt compiler for explicit R source leaves."""
import hashlib,json,math,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=[["portable_lattice/l07/parallel-reference-declared-path-handoff/path_handoff.py",12436,"1cd3dc7d9fceba1775ea299211f4764f6f4853701e20802501c4619eb82ababd"],["portable_lattice/l07/parallel-reference-change-decomposition/change_decomposition.py",11038,"f10c47ec245011bb4424bc77501f5443600749c22b0f3651667c290e60b8a95b"],["portable_lattice/l07/parallel-reference-quality-contract/parallel_contract.py",9583,"20078448f700808c1b3c82510594b53c18bfae30cffec1d0967832aa598c3daa"],["portable_lattice/l07/foreign_key_audit.py",5004,"38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17"],["portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py",10073,"dc23247642c53e2cd1565cf4dd1751e11ddaa86c0f28acb4bda10b128a535721"],["portable_lattice/l17/provenance_dag.py",8332,"ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6"]]
R=PINS[0][0];Q=PINS[1][0];P=PINS[2][0];FK=PINS[3][0];G=PINS[4][0];DAG=PINS[5][0]
CELLS=('c0p0','c0p1','c1p0','c1p1')
Q_LIMIT=4*(4*1048576+4096)+16384;G_LIMIT=524288;R_LIMIT=Q_LIMIT+4*G_LIMIT+8192
LIMIT=R_LIMIT;OUT=R_LIMIT+1048576
class PinError(ValueError):pass
def need(v):
 if not v:raise ValueError('INVALID_REFERENCE_COMPILER')
def exact(x,k):need(type(x)is dict and set(x)==set(k))
def cj(v,ascii=True):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=ascii,allow_nan=False).encode('ascii' if ascii else 'utf-8')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=17 and s!='-0' and abs(int(s))<=2**53-1);return int(s)
def real(s):need(len(s)<=128);v=float(s);need(math.isfinite(v));return v
def no(_):raise ValueError('NONFINITE')
def parse(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no)
def digest(v):return sha(cj(v))
def pin(x):need(type(x)is str and re.fullmatch('[0-9a-f]{64}',x) is not None)
def bounded(x,n):need(type(x)is int and 0<=x<=n)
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
def run(root,path,q):
 cap,timeout={R:(R_LIMIT,1800),Q:(Q_LIMIT,900),P:(4*1048576+4096,180),FK:(1048576,120),G:(G_LIMIT,180),DAG:(G_LIMIT,120)}[path]
 b=cj(q);need(len(b)<=cap)
 z=subprocess.run([sys.executable,'-I','-B',str(root/path)],input=b,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},capture_output=True,timeout=timeout)
 need(z.returncode==0 and not z.stderr and len(z.stdout)<=1048576);r=parse(z.stdout);need(cj(r)+b'\n'==z.stdout)
 return r,sha(z.stdout),sha(z.stdout[:-1])
def validate(v):
 required=('children','parent_snapshots','relations','row_pairs','global_limits','graph')
 need(type(v)is dict and set(v) in (set(required),set(required)|{'emit_compiled_envelope'}));emit=v.get('emit_compiled_envelope',False);need(type(emit)is bool)
 ch=v['children'];ps=v['parent_snapshots'];rels=v['relations'];pairs=v['row_pairs'];gr=v['graph'];cap=v['global_limits']
 exact(ch,('before','after'));exact(ps,('before','after'));exact(cap,('max_any_violating_rows','max_any_withheld_rows'))
 for k in cap:bounded(cap[k],256)
 need(type(rels)is list and 2<=len(rels)<=4);nrels=len(rels)
 for axis in ('before','after'):
  need(type(ch[axis])is list and len(ch[axis])<=128 and all(type(x)is dict for x in ch[axis]))
  need(type(ps[axis])is list and len(ps[axis])==nrels and all(type(x)is list and all(type(r)is dict for r in x) for x in ps[axis]))
 for a in ('before','after'):
  for b in ('before','after'):need(len(ch[a])+sum(len(x) for x in ps[b])<=128)
 n=len(ch['before']);need(len(ch['after'])==n and type(pairs)is list and len(pairs)==n and all(type(x)is list and len(x)==2 and all(type(i)is int and 0<=i<n for i in x) for x in pairs));need({x[0] for x in pairs}==set(range(n))=={x[1] for x in pairs})
 mapping=[]
 for r in rels:
  exact(r,('parent_keys','child_keys','absent_policy','null_policy','max_violating_rows','max_withheld_rows','transition'))
  pk,ck=r['parent_keys'],r['child_keys'];need(type(pk)is list and type(ck)is list and 1<=len(pk)==len(ck)<=8 and all(type(k)is str and bool(k.strip()) for k in pk+ck) and len(set(pk))==len(pk) and len(set(ck))==len(ck))
  need(r['absent_policy'] in ('allowed','violated','withheld') and r['null_policy'] in ('allowed','violated','withheld'))
  bounded(r['max_violating_rows'],256);bounded(r['max_withheld_rows'],256)
  z=r['transition'];exact(z,('parent_dataset_id','step_id','child_dataset_id'));t=tuple(z[k] for k in ('parent_dataset_id','step_id','child_dataset_id'))
  need(all(type(x)is str and bool(x.strip()) for x in t) and t not in mapping and t[0]!=t[2]);mapping.append(t)
 child=mapping[0][2];need(len({t[2] for t in mapping})==1 and len({t[0] for t in mapping})==len(mapping))
 exact(gr,('datasets','steps','source_dataset_id','target_dataset_id'))
 ds=gr['datasets'];steps=gr['steps'];need(type(ds)is list and 2<=len(ds)<=32 and type(steps)is list and 1<=len(steps)<=32)
 mapped={child}|{t[0] for t in mapping};ids=set()
 for x in ds:
  exact(x,('dataset_id','kind','sha256'));k=x['dataset_id'];need(type(k)is str and k not in ids and x['kind'] in ('external','generated'));ids.add(k)
  if k in mapped:need(x['sha256'] is None)
  else:pin(x['sha256'])
 need(mapped<=ids and gr['source_dataset_id'] in ids and gr['target_dataset_id'] in ids and gr['source_dataset_id']!=gr['target_dataset_id'])
 es=set();stids=set()
 for s in steps:
  exact(s,('step_id','inputs','outputs'));k=s['step_id'];need(type(k)is str and k not in stids);stids.add(k)
  for key in ('inputs','outputs'):
   x=s[key];need(type(x)is list and all(type(i)is str and i in ids for i in x) and len(set(x))==len(x))
  for a in s['inputs']:
   for b in s['outputs']:es.add((a,k,b))
 need(len(es)<=128 and set(mapping)<=es)
 return emit,mapping,child
def compile_cell(root,v,label,ca,pa,mapping,child):
 ch=v['children'][ca];parents=v['parent_snapshots'][pa];rels=v['relations'];graph=v['graph']
 data={t[0]:p for t,p in zip(mapping,parents)};data[child]=ch
 ds=[dict(x,sha256=sha(cj(data[x['dataset_id']],False))) if x['dataset_id'] in data else x for x in graph['datasets']]
 gg=dict(datasets=ds,steps=graph['steps'])
 dg,dag_lf,dag_nolf=run(root,DAG,gg);need(dg['valid'] is True)
 links=[];pr=[];fkledger=[]
 for t,rel,par in zip(mapping,rels,parents):
  raw=dict(parents=par,children=ch,parent_keys=rel['parent_keys'],child_keys=rel['child_keys'])
  fd,lf,nolf=run(root,FK,raw)
  # Actual FK receipt includes its literal key order and counts for the supplied rows.
  need(cj(fd['parent_keys'])==cj(rel['parent_keys']) and cj(fd['child_keys'])==cj(rel['child_keys']) and fd['counts']['parents']['input']==len(par) and fd['counts']['children']['input']==len(ch))
  pr.append({k:rel[k] for k in ('parent_keys','child_keys','absent_policy','null_policy','max_violating_rows','max_withheld_rows')}|dict(parents=par,stdout_sha256=lf))
  links.append(dict(**rel['transition'],parent_keys=rel['parent_keys'],child_keys=rel['child_keys'],receipt_sha256=nolf));fkledger.append(dict(request_sha256=digest(raw),stdout_sha256_including_lf=lf,receipt_sha256_excluding_lf=nolf))
 p_req=dict(children=ch,relationships=pr,**v['global_limits']);p,ph,_=run(root,P,p_req);need(p['schema']=='pocket.lattice.l07.parallel_reference_quality_contract.v1' and p['request_sha256']==digest(p_req) and p['supplied_child_rows']==len(ch) and all(z['stdout_sha256']==x['stdout_sha256'] for z,x in zip(p['relations'],pr)) and len(p['relations'])==len(pr))
 g_req=dict(graph=gg,graph_receipt_sha256=dag_nolf,row_digest_domain='utf8_sorted_json_rows_v1',dataset_rows=[dict(dataset_id=x['dataset_id'],rows=data[x['dataset_id']]) for x in ds if x['dataset_id'] in data],relationships=links,source_dataset_id=graph['source_dataset_id'],target_dataset_id=graph['target_dataset_id'])
 g,gh,_=run(root,G,g_req);need(g['schema']=='pocket.lattice.l17.relationship_path_integrity.v1' and g['input_sha256']==digest(g_req) and g['graph_receipt_sha256']==dag_nolf and g['actual_fk_receipt_count']==len(links))
 status={(z['parent_dataset_id'],z['step_id'],z['child_dataset_id']):z for z in g['transition_statuses']};need(all(status[t]['receipt_sha256']==x['receipt_sha256'] for t,x in zip(mapping,links)))
 need(all(g[k] is False for k in ('graph_modified','source_truth_verified','actual_lineage_verified','raw_rows_disclosed','actual_execution_performed')))
 return dict(request=p_req,stdout_sha256=ph),dict(request=g_req,stdout_sha256=gh),dict(cell=label,fk_receipts=fkledger,parallel_request_sha256=digest(p_req),parallel_stdout_sha256=ph,dag_request_sha256=digest(gg),dag_stdout_sha256_including_lf=dag_lf,dag_receipt_sha256_excluding_lf=dag_nolf,graph_request_sha256=digest(g_req),graph_stdout_sha256=gh)
def audit(v):
 emit,mapping,child=validate(v);held=checked();pc={};gc={};ledger=[]
 with tempfile.TemporaryDirectory(prefix='l07-fixed-compiler-') as d:
  root=Path(d)
  for rel,b in held:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  for name,ca,pa in [('c0p0','before','before'),('c0p1','before','after'),('c1p0','after','before'),('c1p1','after','after')]:
   pc[name],gc[name],a=compile_cell(root,v,name,ca,pa,mapping,child);ledger.append(a)
  q_req=dict(cells=pc,row_pairs=v['row_pairs']);q,qh,_=run(root,Q,q_req)
  need(q['schema']=='pocket.lattice.l07.parallel_reference_change_decomposition.v1' and q['request_sha256']==digest(q_req) and q['cell_stdout_sha256']==[pc[k]['stdout_sha256'] for k in CELLS])
  r_req=dict(reference_change=dict(request=q_req,stdout_sha256=qh),graph_cells=gc,relation_mapping=[x['transition'] for x in v['relations']])
  r,rh,_=run(root,R,r_req)
  need(r['schema']=='pocket.lattice.l07.parallel_reference_declared_path_handoff.v1' and r['request_sha256']==digest(r_req) and r['reference_change_stdout_sha256']==qh and [x['graph_stdout_sha256'] for x in r['cells']]==[gc[k]['stdout_sha256'] for k in CELLS])
  need(all(r[k] is False for k in ('actual_lineage_verified','actual_identity_inferred','source_truth_verified','causal_effect_inferred','route_selected','repair_performed','actual_execution_performed','raw_ids_emitted')))
  for rel,b in held:need((root/rel).read_bytes()==b)
 return dict(schema='pocket.lattice.l07.explicit_reference_handoff_compiler.v1',request_sha256=digest(v),stage_ledger=dict(cells=ledger,reference_change_request_sha256=digest(q_req),reference_change_stdout_sha256=qh,compiled_handoff_request_sha256=digest(r_req),compiled_handoff_stdout_sha256=rh),verified_handoff=r,compiled_reference_handoff=dict(request=r_req,stdout_sha256=rh) if emit else None,compiled_envelope_emitted=emit,compiled_envelope_contains_caller_literal_data_not_sanitized=emit,scope='Fixed compiler of explicit supplied synthetic typed rows, policies and literal declared graph only. Default digest ledger and anonymous verified R receipt; optional exact caller-data envelope is not sanitized and is for local synthetic use only. No source truth, inference, selection, repair or sharing.',externally_shared=False,source_truth_verified=False,route_selected=False,actual_action_performed=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT);v=parse(raw);need(len(cj(v))<=LIMIT);out=cj(audit(v))+b'\n';need(len(out)<=OUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_REFERENCE_COMPILER"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
