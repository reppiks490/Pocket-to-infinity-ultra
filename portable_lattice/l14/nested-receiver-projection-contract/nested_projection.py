"""Exact explicitly mapped nested scalar projection and receiver evidence."""
import base64,collections,hashlib,json,math,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l15/collection-cardinality-reconciliation/collection_cardinality.py', 16201, '4802de23b08b0688e8a058cdf0279cb77dad823856001fe56d2ceacd5319f907'), ('portable_lattice/l15/source-bound-joint/source_bound.py', 11506, 'edea918877f3ff98d48fd834e9a31cf8fbd960a49bc9bf3b614141a068f9e1c6'), ('portable_lattice/l15/nested_shape.py', 7604, '04ce1ba4d5ec6043aa5c82aa81e2fced4d2171c93873438e58ebe828b9dd125d'), ('portable_lattice/l15/parent-context/parent_context.py', 14677, 'd518f6da7a4e205b5fd39d5d564f6b943eebb196eed678002536d5a94a77dae4'), ('portable_lattice/l15/parent-joint-support/joint_support.py', 8941, '4b1397e3925cb4d41d3c8acdce7cb1a92e75b5d42d2ba228f9a853042816f05e'), ('portable_lattice/l16/quarantine.py', 4694, '7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0'), ('portable_lattice/l16/chunk-stream/stream_quarantine.py', 6403, '9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d'), ('portable_lattice/l16/stream-resume/stream_resume.py', 9453, '88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0'), ('portable_lattice/l15/nested-collection-contract-regression/collection_regression.py', 17030, '76adf146a8da64942d6a0d2ab6bedf21cd65d3686e8babf78ecd67cf0aaa7c26'), ('portable_lattice/l14/inert_table.py', 6389, 'fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a'), ('portable_lattice/l14/range-proof/range_proof.py', 9284, 'aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114'), ('portable_lattice/l14/multi-range-proof/multi_range.py', 7075, '95fa929a0c64867fbe11ec35fd4ad1eeb345ffd253e1c43c950b64c4ac267181'), ('portable_lattice/l14/detached-group-admission/detached_group_admission.py', 10624, 'a87858fa4d7954bad49337706eb7d2c7f3d3c8fe337574fc6cbc79d66cbf28d4'), ('portable_lattice/l14/detached-coverage-admission/coverage_admission.py', 9485, '054db209e1101afc8b599f3775aa8751a5284b956a56ef713240e2f37c0268e6'), ('portable_lattice/l14/ordered-transport-admission/ordered_transport.py', 7358, '3ccbe3614feab98a44e9569f3ba65c8353985b7f6c804b438c7b5276714b127a'), ('portable_lattice/l14/explicit-column-transport-admission/column_admission.py', 10052, 'c93dd409cda41b19535c9deefd59d4f9d942d73fa4dd3c63c4f192f347f17d87'), ('portable_lattice/l14/receiver-quality-contract/quality_contract.py', 9535, '246a7feaecc5b833fff09dad43773f037119cb512e9924bb112724708f0081b9'), ('portable_lattice/l15/multi-collection-co-conformance/joint_collection.py', 8813, 'ba28dabaf3bb06a52c24c3385eed9793ed5b6efefa43594b5cc110da5538dc3d'), ('portable_lattice/l14/disjoint-receiver-quality-rollup/quality_rollup.py', 11746, '7a250d2c86bc5152a54259fb527202dda96e90278a80cf0ed23f5ae0e9133cb2'))
G='portable_lattice/l15/multi-collection-co-conformance/joint_collection.py';O='portable_lattice/l14/disjoint-receiver-quality-rollup/quality_rollup.py';Q='portable_lattice/l16/quarantine.py';I='portable_lattice/l14/inert_table.py'
M_LIMIT=6*1024*1024+8192;O_LIMIT=4*M_LIMIT+8192;G_LIMIT=2*(2*1048576+4096)+4096;LIMIT=30*1048576
LABELS=('unchanged','same_type_changed','type_changed')
FLAGS=('global_changed_budget_pass','global_type_changed_budget_pass','row_budget_pass')
class PinError(ValueError):pass
def need(v):
 if not v:raise ValueError('INVALID_NESTED_RECEIVER_PROJECTION')
def exact(x,k):need(type(x)is dict and set(x)==set(k))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=312 and s!='-0');return int(s)
def real(s):need(len(s)<=312);v=float(s);need(math.isfinite(v));return v
def no(_):raise ValueError('NONFINITE')
def parse(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no)
def bounded(v,maxv):need(type(v)is int and 0<=v<=maxv);return v
def checked():
 held=[]
 for rel,n,h in PINS:
  try:
   p=ROOT/rel
   if any(x.is_symlink() for x in (p,*p.parents) if ROOT in (x,*x.parents)):raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  held.append((rel,b))
 return held
def call(root,path,raw,max_input):
 need(path in (G,O,Q,I) and len(raw)<=max_input)
 z=subprocess.run([sys.executable,'-I','-B',str(root/path)],input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=600)
 need(z.returncode==0 and not z.stderr and len(z.stdout)<=6*1048576)
 # Original Q may contain wider unrelated scalar integers in its receipt.
 # It has already validated exact raw source; parse that outer record
 # separately from the selected document grammar.
 r=json.loads(z.stdout.decode('utf-8','strict'),object_pairs_hook=unique,parse_constant=no) if path==Q else parse(z.stdout)
 need(canon(r)+b'\n'==z.stdout);return r,z.stdout
def indices(rs):
 need(type(rs)is list and 1<=len(rs)<=16);out=[];last=-1
 for x in rs:
  exact(x,('start','end'));a,b=x['start'],x['end'];need(type(a)is int and type(b)is int and 0<=a<b<=1000 and last<a);out.extend(range(a,b));last=b
 return out
def token(t):
 need(type(t)is str and len(t)<=16416 and re.fullmatch('L14_[A-Za-z0-9_-]+',t) is not None);s=t[4:];b=base64.b64decode(s+'='*(-len(s)%4),altchars=b'-_',validate=True);v=parse(b)
 need(type(v) in (str,int,float,bool,type(None)) and (type(v)is not str or len(v.encode('utf-8','strict'))<=2048) and (type(v)is not int or v.bit_length()<=1024))
 need(b==canon(v) and t=='L14_'+base64.urlsafe_b64encode(b).decode('ascii').rstrip('='));return v
def path(q):
 c=q['column_request'];o=c['ordered_request'];j=o['coverage']['request']
 return c,o,j
def reconstruct(q):
 c,o,j=path(q);order=o['ordered_expected_ordinals'];perm=c['received_column_order'];h=None;rows={}
 for p in j['deliveries']:
  a=p['request'];header=a['header_tokens'];ix=indices(a['expected_group_ranges']);need(len(ix)==len(a['selected_rows']))
  if h is None:h=header
  else:need(canon(h)==canon(header))
  for k,row in zip(ix,a['selected_rows']):need(k not in rows);rows[k]=row
 need(set(rows)==set(order)==set(indices(j['expected_ranges'])) and sorted(perm)==list(range(len(h))))
 return [token(h[i]) for i in perm],[[token(rows[k][i]) for i in perm] for k in order],perm
def limits(q,n,c):
 exact(q,('max_changed_cells','max_type_changed_cells','max_changed_cells_per_row','column_limits'))
 bounded(q['max_changed_cells'],n*c);bounded(q['max_type_changed_cells'],n*c);bounded(q['max_changed_cells_per_row'],c)
 need(type(q['column_limits'])is list and 1<=len(q['column_limits'])<=8)
 out=[]
 for x in q['column_limits']:
  exact(x,('original_column','max_same_type_changed','max_type_changed'));out.append(bounded(x['original_column'],c-1));bounded(x['max_same_type_changed'],n);bounded(x['max_type_changed'],n)
 need(len(set(out))==len(out));return out
def quality(counts,rows,cols,p):
 pol=[]
 for x in p['column_limits']:
  c=cols[x['original_column']];a,b=c['same_type_changed'],c['type_changed'];pol.append(dict(same_type_changed=a,type_changed=b,budget_pass=a<=x['max_same_type_changed'] and b<=x['max_type_changed']))
 g=sum(rows)<=p['max_changed_cells'];t=counts['type_changed']<=p['max_type_changed_cells'];over=sum(x>p['max_changed_cells_per_row'] for x in rows);rp=over==0
 return dict(quality_contract_satisfied=g and t and rp and all(x['budget_pass'] for x in pol),cell_counts=counts,maximum_changed_cells_in_row=max(rows),rows_exceeding_budget=over,global_changed_budget_pass=g,global_type_changed_budget_pass=t,row_budget_pass=rp,column_policy_results=pol)
STATES=('met','not_met','withheld')
ROW_CLASSES=('unchanged','same_type_only_changed','any_type_changed')
class AbsentPath(ValueError):pass
class UnsupportedScalar(ValueError):pass
def nested_int(s):need(len(s)<=17);v=int(s);need(abs(v)<=2**53-1);return v
def nested_real(s):need(len(s)<=512);v=float(s);need(math.isfinite(v));return v
def document(s):
 need(type(s) is str and len(s.encode('utf-8','strict'))<=32768)
 return json.loads(s,object_pairs_hook=unique,parse_int=nested_int,parse_float=nested_real,parse_constant=no)
def actual(root,w,which):
 exact(w,('request','stdout_sha256'));h=w['stdout_sha256'];need(type(h) is str and re.fullmatch('[0-9a-f]{64}',h) is not None)
 r,raw=call(root,which,canon(w['request']),G_LIMIT if which==G else O_LIMIT)
 need(sha(raw)==h and r['request_sha256']==sha(canon(w['request'])))
 return r
def nested_docs(root,q,label,r):
 left=q['left']['request'];right=q['right']['request'];n=left['nested_request'];res=n[label+'_resume']
 need(canon(res)==canon(right['nested_request'][label+'_resume']) and n['document_field']==right['nested_request']['document_field'])
 need(res['operation']=='resume' and type(res['total_bytes']) is int and 0<=res['total_bytes']<=262144)
 raw=bytearray()
 for x in res['prefix']['chunks']+res['suffix_chunks']:
  y=x['base64'];need(type(y) is str and len(y)<=4*((262144-len(raw)+2)//3));b=base64.b64decode(y,validate=True)
  need(x['offset']==len(raw) and x['length']==len(b) and x['sha256']==sha(b) and base64.b64encode(b).decode('ascii')==y and len(raw)+len(b)<=262144);raw.extend(b)
 raw=bytes(raw);need(len(raw)==res['total_bytes'] and sha(raw)==res['source_sha256'])
 z,_=call(root,Q,raw,262144);need(z['input_sha256']==sha(raw))
 parts=raw.split(b'\n');lines=[a+b'\n' for a in parts[:-1]]+([parts[-1]] if parts[-1] else []);need(len(lines)<=256)
 docs={};seen=set()
 for state in ('accepted','rejected'):
  for x in z[state]:
   i=x['line'];need(type(i) is int and 1<=i<=len(lines) and i not in seen and x['sha256']==sha(lines[i-1]));seen.add(i)
   if state=='accepted':docs[i]=document(x['record'][n['document_field']])
 need(seen==set(range(1,len(lines)+1)) and z['counts']==dict(lines=len(lines),accepted=len(docs),rejected=len(lines)-len(docs)))
 need(len(docs)==r['accepted_documents'] and len(lines)-len(docs)==r['rejected_physical_lines'])
 return docs
def reach(d,path,i=0,visits=None):
 if visits is None:visits=[0]
 visits[0]+=1;need(visits[0]<=8192)
 if i==len(path):return [d]
 s=path[i]
 if 'key' in s:return reach(d[s['key']],path,i+1,visits) if type(d) is dict and s['key'] in d else []
 if type(d) is not list:return []
 if 'index' in s:return reach(d[s['index']],path,i+1,visits) if 0<=s['index']<len(d) else []
 return [v for x in d for v in reach(x,path,i+1,visits)]
def collection_state(doc,q,visits):
 arr=[x for x in reach(doc,q['collection_path'],visits=visits) if type(x) is list];rr=q['raw_cardinality'];oc=q['object_cardinality']
 return 'withheld' if not arr else 'met' if all(rr['min']<=len(a)<=rr['max'] and oc['min']<=sum(type(x) is dict for x in a)<=oc['max'] for a in arr) else 'not_met'
def nested_states(q,docs,r):
 out={};matrix={a:{b:0 for b in STATES} for a in STATES};v=[ [0],[0] ]
 for i,d in docs.items():
  a,b=[collection_state(d,q[k]['request'],v[j]) for j,k in enumerate(('left','right'))]
  out[i]=(a,b);matrix[a][b]+=1
 need(matrix==r['joint_counts'])
 need({x:sum(matrix[x].values()) for x in STATES}==r['marginals']['left'] and {x:sum(matrix[y][x] for y in STATES) for x in STATES}==r['marginals']['right'])
 both=sum(matrix[a][b] for a in STATES[:2] for b in STATES[:2]);met=matrix['met']['met'];reason='strict_rejected' if q['rejected_policy']=='strict_no_rejected' and r['rejected_physical_lines'] else 'zero_both_observed_documents' if not both else None
 need(r['both_observed_documents']==both and r['both_met_documents']==met and r['withheld_reason']==reason and r['qualification']==('withheld' if reason else 'observed') and r['both_met_fraction']==(None if reason else dict(numerator=met,denominator=both)))
 return out,matrix
def receiver_rows(root,q,r):
 # O validated all original M/coverage receipts; only compare own proved
 # selected rows after O's all-comparable qualification.
 need(r['global_quality_evaluated'] is True and r['global_quality'] is not None)
 ct=dict.fromkeys(LABELS,0);rows=[];result={};cols=None;header=None
 for part in q['partitions']:
  s=part['request'];h,expect,perm=reconstruct(s);_,o,_=path(s);order=o['ordered_expected_ordinals'];c=len(h)
  if header is None:header=h;cols=[collections.Counter() for _ in range(c)]
  else:need(canon(header)==canon(h))
  dec,_=call(root,I,canon(dict(operation='decode',**o['received'])),M_LIMIT)
  need(canon(dec['headers'])==canon(h) and len(dec['rows'])==len(expect)==len(order))
  for i,a,b in zip(order,expect,dec['rows']):
   need(i not in result and len(a)==len(b)==c);orig=[None]*c;rowct=dict.fromkeys(LABELS,0)
   for j,(x,y) in enumerate(zip(a,b)):
    orig[perm[j]]=x;label='unchanged' if canon(x)==canon(y) else 'same_type_changed' if type(x) is type(y) else 'type_changed';ct[label]+=1;cols[perm[j]][label]+=1;rowct[label]+=1
   n=rowct['same_type_changed']+rowct['type_changed'];rows.append(n);kind='any_type_changed' if rowct['type_changed'] else 'same_type_only_changed' if rowct['same_type_changed'] else 'unchanged'
   result[i]=(orig,kind,rowct)
 need(list(result)==q['target_order'] and len(rows)==len(q['target_order']) and sum(ct.values())==len(rows)*len(header) and sum(rows)==ct['same_type_changed']+ct['type_changed'])
 need(quality(ct,rows,cols,q['global_limits'])==r['global_quality'])
 return result,ct
def literal_path(v,steps):
 for s in steps:
  if 'key' in s:
   if type(v) is not dict or s['key'] not in v:raise AbsentPath()
   v=v[s['key']]
  else:
   if type(v) is not list or s['index']>=len(v):raise AbsentPath()
   v=v[s['index']]
 if type(v) not in (str,int,float,bool,type(None)):raise UnsupportedScalar()
 if type(v) is str:
  try:
   if len(v.encode('utf-8','strict'))>2048:raise UnsupportedScalar()
  except UnicodeError:raise UnsupportedScalar() from None
 if type(v) is int and v.bit_length()>1024:raise UnsupportedScalar()
 if type(v) is float and not math.isfinite(v):raise UnsupportedScalar()
 return v
def audit(q):
 exact(q,('nested','receiver','nested_side','column_paths','bindings'));need(len(canon(q))<=LIMIT)
 label=q['nested_side'];need(label in ('before','after'));paths=q['column_paths'];bs=q['bindings'];need(type(paths) is list and 1<=len(paths)<=64 and type(bs) is list and 1<=len(bs)<=128)
 for steps in paths:
  need(type(steps) is list and len(steps)<=24)
  for s in steps:
   need(type(s) is dict and len(s)==1)
   if 'key' in s:need(type(s['key']) is str and len(s['key'].encode('utf-8','strict'))<=128)
   else:exact(s,('index',));need(type(s['index']) is int and 0<=s['index']<1000)
 source=checked();gq=q['nested']['request'];oq=q['receiver']['request']
 with tempfile.TemporaryDirectory(prefix='l14-nested-projection-') as d:
  root=Path(d)
  for rel,b in source:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  g=actual(root,q['nested'],G);o=actual(root,q['receiver'],O)
  need(g['schema']=='pocket.lattice.l15.multi_collection_co_conformance.v1' and o['schema']=='pocket.lattice.l14.disjoint_receiver_quality_rollup.v1')
  need(all(g[k] is False for k in ('raw_payload_disclosed','inferred_identity','source_completeness_verified','automatic_action_performed')) and all(o[k] is False for k in ('source_authenticity_verified','ordinal_identity_authenticated','raw_tokens_disclosed','repair_performed','actual_sharing_performed','authorization_granted')))
  r=g['sides'][label];docs=nested_docs(root,gq,label,r);states,mat=nested_states(gq,docs,r)
  target=oq['target_order'];need(len(target)==o['declared_target_row_count'] and len(paths)==len(oq['partitions'][0]['request']['column_request']['received_column_order']))
  seen_docs=set();seen_targets=set()
  for b in bs:
   exact(b,('physical_line_ordinal','target_row_ordinal'));i,j=b['physical_line_ordinal'],b['target_row_ordinal'];need(type(i) is int and type(j) is int and i in docs and j in target and i not in seen_docs and j not in seen_targets);seen_docs.add(i);seen_targets.add(j)
  result=None;receiver_ct=None
  if o['global_quality_evaluated']:result,receiver_ct=receiver_rows(root,oq,o)
  else:need(o['global_quality'] is None)
  for rel,b in source:need((root/rel).read_bytes()==b)
 withheld=g['sides'][label]['qualification']!='observed' or result is None
 matrix=None;ok=bad=unavailable=0;reasons=dict(missing_or_wrong_path=0,non_scalar_or_unrepresentable=0);nulls=0;bound_cells=None
 if not withheld:
  matrix={a:{b:dict.fromkeys(ROW_CLASSES,0) for b in STATES} for a in STATES};bound_cells=dict.fromkeys(LABELS,0)
  for binding in bs:
   i,j=binding['physical_line_ordinal'],binding['target_row_ordinal'];projected=[]
   try:
    for p in paths:projected.append(literal_path(docs[i],p))
   except AbsentPath:unavailable+=1;reasons['missing_or_wrong_path']+=1;continue
   except UnsupportedScalar:unavailable+=1;reasons['non_scalar_or_unrepresentable']+=1;continue
   orig,klass,ct=result[j]
   if canon(projected)!=canon(orig):bad+=1;continue
   ok+=1;nulls+=sum(v is None for v in projected)
   a,b=states[i];matrix[a][b][klass]+=1
   for k in LABELS:bound_cells[k]+=ct[k]
  need(ok+bad+unavailable==len(bs) and sum(sum(sum(x.values()) for x in y.values()) for y in matrix.values())==ok and sum(bound_cells.values())==ok*len(paths))
 return dict(schema='pocket.lattice.l14.nested_receiver_projection_contract.v1',scope='One explicitly selected supplied nested side and caller-nominated line-to-row mapping, exact literal scalar projections compared to original proved table cells before relating collection conformance to receiver evidence. No inferred flattening, identity or sharing.',request_sha256=sha(canon(q)),nested_stdout_sha256=q['nested']['stdout_sha256'],receiver_stdout_sha256=q['receiver']['stdout_sha256'],nested_side=label,accepted_documents=len(docs),rejected_physical_lines=r['rejected_physical_lines'],declared_target_rows=len(target),mapped_count=len(bs),unmapped_accepted_documents=len(docs)-len(bs),unmapped_target_rows=len(target)-len(bs),nested_joint_counts=mat,nested_scope_qualification=r['qualification'],nested_withheld_reason=r['withheld_reason'],receiver_global_quality_evaluated=o['global_quality_evaluated'],receiver_global_cell_counts=receiver_ct,mapping_withheld_count=len(bs) if withheld else 0,projection_verified_count=None if withheld else ok,projection_mismatch_count=None if withheld else bad,projection_unavailable_count=None if withheld else unavailable,projection_unavailable_reasons=None if withheld else reasons,verified_literal_null_cells=None if withheld else nulls,projection_bound_receiver_cell_counts=bound_cells,joint_matrix=matrix,source_authenticity_verified=False,inferred_identity=False,raw_payload_disclosed=False,actual_sharing_performed=False,repair_performed=False,authorization_granted=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT);out=canon(audit(parse(raw)))+b'\n';need(len(out)<=262144);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_NESTED_RECEIVER_PROJECTION"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
