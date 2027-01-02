"""Disjoint caller-selected receiver quality rollup; no repair or sharing."""
import base64,collections,hashlib,json,math,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=[["portable_lattice/l14/inert_table.py",6389,"fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a"],["portable_lattice/l14/range-proof/range_proof.py",9284,"aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114"],["portable_lattice/l14/multi-range-proof/multi_range.py",7075,"95fa929a0c64867fbe11ec35fd4ad1eeb345ffd253e1c43c950b64c4ac267181"],["portable_lattice/l14/detached-group-admission/detached_group_admission.py",10624,"a87858fa4d7954bad49337706eb7d2c7f3d3c8fe337574fc6cbc79d66cbf28d4"],["portable_lattice/l14/detached-coverage-admission/coverage_admission.py",9485,"054db209e1101afc8b599f3775aa8751a5284b956a56ef713240e2f37c0268e6"],["portable_lattice/l14/ordered-transport-admission/ordered_transport.py",7358,"3ccbe3614feab98a44e9569f3ba65c8353985b7f6c804b438c7b5276714b127a"],["portable_lattice/l14/explicit-column-transport-admission/column_admission.py",10052,"c93dd409cda41b19535c9deefd59d4f9d942d73fa4dd3c63c4f192f347f17d87"],["portable_lattice/l14/receiver-quality-contract/quality_contract.py",9535,"246a7feaecc5b833fff09dad43773f037119cb512e9924bb112724708f0081b9"]]
M='portable_lattice/l14/receiver-quality-contract/quality_contract.py';I='portable_lattice/l14/inert_table.py'
M_LIMIT=6*1024*1024+8192;LIMIT=4*M_LIMIT+8192
LABELS=('unchanged','same_type_changed','type_changed')
FLAGS=('global_changed_budget_pass','global_type_changed_budget_pass','row_budget_pass')
class PinError(ValueError):pass
def need(v):
 if not v:raise ValueError('INVALID_DISJOINT_RECEIVER_ROLLUP')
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
def call(root,path,q):
 need(path in (M,I));raw=canon(q);need(len(raw)<=M_LIMIT)
 z=subprocess.run([sys.executable,'-I','-B',str(root/path)],input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=180)
 need(z.returncode==0 and not z.stderr and len(z.stdout)<=M_LIMIT)
 r=parse(z.stdout);need(canon(r)+b'\n'==z.stdout);return r,z.stdout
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
def side(root,b):
 q=b['request'];r,raw=call(root,M,q);need(sha(raw)==b['stdout_sha256'] and r['schema']=='pocket.lattice.l14.receiver_quality_contract.v1' and r['input_sha256']==sha(canon(q)) and r['column_stdout_sha256']==q['column_stdout_sha256'])
 need(all(r[k] is False for k in ('source_authenticity_verified','ordinal_identity_authenticated','raw_tokens_disclosed','thresholds_inferred','repair_performed','actual_sharing_performed','authorization_granted')))
 if r['column_admission_status'] in ('coverage_withheld','header_mismatch','row_count_mismatch'):
  need(r['quality_evaluated'] is False and all(r[k] is None for k in ('quality_contract_satisfied','cell_counts','maximum_changed_cells_in_row','rows_exceeding_budget',*FLAGS,'column_policy_results')))
  return dict(column_admission_status=r['column_admission_status'],quality_contract_satisfied=None),None
 need(r['quality_evaluated'] is True and r['column_admission_status'] in ('identity_match','explicit_permutation_match','content_mismatch'))
 h,expected,perm=reconstruct(q);c=len(h);n=len(expected)
 _,o,_=path(q);dec,_=call(root,I,dict(operation='decode',**o['received']))
 need(canon(dec['headers'])==canon(h) and len(dec['rows'])==n and all(len(x)==c for x in dec['rows']))
 counts=dict.fromkeys(LABELS,0);cols=[collections.Counter() for _ in range(c)];rows=[]
 for a,b in zip(expected,dec['rows']):
  need(len(a)==len(b)==c);nchanged=0
  for j,(x,y) in enumerate(zip(a,b)):
   s='unchanged' if canon(x)==canon(y) else 'same_type_changed' if type(x)is type(y) else 'type_changed';counts[s]+=1;cols[perm[j]][s]+=1;nchanged+=s!='unchanged'
  rows.append(nchanged)
 need(sum(counts.values())==n*c and sum(rows)==counts['same_type_changed']+counts['type_changed'] and all(sum(col.values())==n for col in cols) and all(sum(col[k] for col in cols)==counts[k] for k in LABELS))
 own={k:q[k] for k in ('max_changed_cells','max_type_changed_cells','max_changed_cells_per_row','column_limits')};limits(own,n,c);expected_result=quality(counts,rows,cols,own)
 need(all(canon(r[k])==canon(v) for k,v in expected_result.items()))
 return dict(column_admission_status=r['column_admission_status'],quality_contract_satisfied=r['quality_contract_satisfied']),(h,counts,rows,cols)
def audit(q):
 exact(q,('target_order','partitions','global_limits'));target=q['target_order'];parts=q['partitions']
 need(type(target)is list and 1<=len(target)<=128 and all(type(i)is int and 0<=i<1000 for i in target) and len(set(target))==len(target))
 need(type(parts)is list and 2<=len(parts)<=4)
 order=[];root_hash=None;perm=None;policy=None
 for b in parts:
  exact(b,('request','stdout_sha256'));need(type(b['stdout_sha256'])is str and re.fullmatch('[0-9a-f]{64}',b['stdout_sha256']) is not None)
  m=b['request'];c,o,j=path(m);p=c['received_column_order'];xs=o['ordered_expected_ordinals']
  need(type(xs)is list and 1<=len(xs)<=128 and all(type(i)is int and 0<=i<1000 for i in xs) and len(xs)==len(set(xs)) and set(xs)==set(indices(j['expected_ranges'])))
  need(j['coverage_mode']=='exact' and j['overlap_policy']=='forbid' and type(j['expected_root']) is str and re.fullmatch('[0-9a-f]{64}',j['expected_root']) is not None)
  need(type(p)is list and 1<=len(p)<=64 and all(type(i)is int for i in p) and sorted(p)==list(range(len(p))))
  if root_hash is None:root_hash=j['expected_root'];perm=p;policy=limits(q['global_limits'],len(target),len(p))
  else:need(root_hash==j['expected_root'] and canon(perm)==canon(p))
  need([x['original_column'] for x in m['column_limits']]==policy);order.extend(xs)
 need(order==target)
 held=checked()
 with tempfile.TemporaryDirectory(prefix='l14-rollup-') as d:
  root=Path(d)
  for rel,b in held:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  results=[side(root,b) for b in parts]
  for rel,b in held:need((root/rel).read_bytes()==b)
 summaries=[x[0] for x in results];evaluated=[x[1] for x in results];rollup=None
 if all(x is not None for x in evaluated):
  ct=dict.fromkeys(LABELS,0);rows=[];cols=[collections.Counter() for _ in perm];h=None
  for g,c,r,cs in evaluated:
   if h is None:h=g
   else:need(canon(h)==canon(g))
   need(len(g)==len(perm) and len(cs)==len(perm))
   for k in LABELS:ct[k]+=c[k]
   rows.extend(r)
   for a,b in zip(cols,cs):a.update(b)
  need(len(rows)==len(target) and sum(ct.values())==len(target)*len(perm) and sum(rows)==ct['same_type_changed']+ct['type_changed'] and all(sum(x.values())==len(target) for x in cols) and all(sum(x[k] for x in cols)==ct[k] for k in LABELS))
  rollup=quality(ct,rows,cols,q['global_limits'])
 return dict(schema='pocket.lattice.l14.disjoint_receiver_quality_rollup.v1',request_sha256=sha(canon(q)),partition_stdout_sha256=[x['stdout_sha256'] for x in parts],partition_count=len(parts),declared_target_row_count=len(target),partition_statuses=summaries,global_quality_evaluated=rollup is not None,global_quality=rollup,scope='Caller-selected disjoint supplied receiver partitions with common literal root and column permutation. Global comparison withheld unless all partitions are comparable; local budgets distinct from global arithmetic. No authenticity, authorization, hidden recovery or repair.',source_authenticity_verified=False,ordinal_identity_authenticated=False,raw_tokens_disclosed=False,repair_performed=False,actual_sharing_performed=False,authorization_granted=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT);q=parse(raw);need(len(canon(q))<=LIMIT);out=canon(audit(q))+b'\n';need(len(out)<=262144);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_DISJOINT_RECEIVER_ROLLUP"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
