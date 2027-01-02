"""Caller-explicit synthetic typed receiver mismatch budgets after actual L gate."""
import base64,hashlib,json,math,os,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
I='portable_lattice/l14/inert_table.py';L='portable_lattice/l14/explicit-column-transport-admission/column_admission.py'
PINS=((L,10052,'c93dd409cda41b19535c9deefd59d4f9d942d73fa4dd3c63c4f192f347f17d87'),('portable_lattice/l14/ordered-transport-admission/ordered_transport.py',7358,'3ccbe3614feab98a44e9569f3ba65c8353985b7f6c804b438c7b5276714b127a'),(I,6389,'fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a'),('portable_lattice/l14/range-proof/range_proof.py',9284,'aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114'),('portable_lattice/l14/multi-range-proof/multi_range.py',7075,'95fa929a0c64867fbe11ec35fd4ad1eeb345ffd253e1c43c950b64c4ac267181'),('portable_lattice/l14/detached-group-admission/detached_group_admission.py',10624,'a87858fa4d7954bad49337706eb7d2c7f3d3c8fe337574fc6cbc79d66cbf28d4'),('portable_lattice/l14/detached-coverage-admission/coverage_admission.py',9485,'054db209e1101afc8b599f3775aa8751a5284b956a56ef713240e2f37c0268e6'))
LIMIT=6*1024*1024+8192
class PinError(ValueError):pass
def need(v):
 if not v:raise ValueError('INVALID_RECEIVER_QUALITY')
def exact(x,k):need(type(x) is dict and set(x)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=312 and s!='-0');return int(s)
def real(s):need(len(s)<=312);v=float(s);need(math.isfinite(v));return v
def no(_):raise ValueError('INVALID_RECEIVER_QUALITY')
def parse(raw):return json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no)
def bounded(v,maxv):need(type(v) is int and 0<=v<=maxv);return v
def sources():
 held=[]
 for rel,n,h in PINS:
  try:
   p=ROOT/rel
   if p.is_symlink() or p.parent.is_symlink():raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  held.append((rel,b))
 return held
def call(root,path,q):
 p=subprocess.run([sys.executable,'-I','-B',str(root/path)],input=canon(q),capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=180)
 need(p.returncode==0 and not p.stderr and len(p.stdout)<=LIMIT);r=parse(p.stdout);need(canon(r)+b'\n'==p.stdout);return r,p.stdout
def indices(r):
 need(type(r) is list and 1<=len(r)<=16);out=[];last=-1
 for x in r:
  exact(x,('start','end'));a,b=x['start'],x['end'];need(type(a) is int and type(b) is int and 0<=a<b<=1000 and last<a);out.extend(range(a,b));last=b
 return out
def token(t):
 need(type(t) is str and len(t)<=16416 and re.fullmatch('L14_[A-Za-z0-9_-]+',t) is not None)
 x=t[4:];b=base64.b64decode(x+'='*(-len(x)%4),altchars=b'-_',validate=True);v=parse(b)
 need(type(v) in (str,int,float,bool,type(None)) and (type(v) is not str or len(v.encode('utf-8','strict'))<=2048) and (type(v) is not int or v.bit_length()<=1024))
 need(b==canon(v) and t=='L14_'+base64.urlsafe_b64encode(b).decode('ascii').rstrip('='));return v
def independently_reconstruct(q):
 k=q['ordered_request'];req=k['coverage']['request'];order=k['ordered_expected_ordinals'];perm=q['received_column_order'];header=None;rows={};seen=Counter()
 for d in req['deliveries']:
  x=d['request'];h=x['header_tokens'];ix=indices(x['expected_group_ranges']);r=x['selected_rows'];need(len(ix)==len(r))
  if header is None:header=h
  else:need(canon(header)==canon(h))
  for i,y in zip(ix,r):need(i not in rows or canon(rows[i])==canon(y));rows[i]=y;seen[i]+=1
 expected=set(indices(req['expected_ranges']));need(len(order)==len(expected)==len(set(order)) and set(order)==expected and expected<=set(rows))
 need(req['coverage_mode']=='at_least' or set(rows)==expected);need(req['overlap_policy']=='allow' or len(seen)==sum(seen.values()))
 c=len(header);need(sorted(perm)==list(range(c)));return [header[j] for j in perm],[[rows[i][j] for j in perm] for i in order],perm
def audit(q):
 exact(q,('column_request','column_stdout_sha256','max_changed_cells','max_type_changed_cells','max_changed_cells_per_row','column_limits'));need(len(canon(q))<=LIMIT)
 request=q['column_request'];h=q['column_stdout_sha256'];need(type(h) is str and re.fullmatch('[0-9a-f]{64}',h) is not None)
 globalmax=bounded(q['max_changed_cells'],8192);typemax=bounded(q['max_type_changed_cells'],8192);rowmax=bounded(q['max_changed_cells_per_row'],64)
 policies=q['column_limits'];need(type(policies) is list and 1<=len(policies)<=8);seen=set()
 for x in policies:
  exact(x,('original_column','max_same_type_changed','max_type_changed'));i=bounded(x['original_column'],63);need(i not in seen);seen.add(i);bounded(x['max_same_type_changed'],128);bounded(x['max_type_changed'],128)
 held=sources()
 with tempfile.TemporaryDirectory(prefix='l14-quality-') as t:
  root=Path(t)
  for path,raw in held:
   p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
  r,raw=call(root,L,request)
  need(sha(raw)==h and r['schema']=='pocket.lattice.l14.explicit_column_transport_admission.v1' and r['input_sha256']==sha(canon(request)) and r['ordered_request_sha256']==sha(canon(request['ordered_request'])) and r['ordered_stdout_sha256']==request['ordered_stdout_sha256'])
  need(all(r[k] is False for k in ('ordinal_identity_authenticated','source_authenticity_verified','hidden_rows_recovered','generated_proof','raw_tokens_disclosed','actual_sharing_performed','repair_performed')))
  out=dict(schema='pocket.lattice.l14.receiver_quality_contract.v1',input_sha256=sha(canon(q)),column_stdout_sha256=h,column_admission_status=r['status'],quality_evaluated=False,quality_contract_satisfied=None,cell_counts=None,maximum_changed_cells_in_row=None,rows_exceeding_budget=None,global_changed_budget_pass=None,global_type_changed_budget_pass=None,row_budget_pass=None,column_policy_results=None,source_authenticity_verified=False,ordinal_identity_authenticated=False,raw_tokens_disclosed=False,thresholds_inferred=False,repair_performed=False,actual_sharing_performed=False,authorization_granted=False)
  if r['status'] in ('coverage_withheld','header_mismatch','row_count_mismatch'):
   need(r['cell_counts'] is None);return out
  need(r['status'] in ('identity_match','explicit_permutation_match','content_mismatch') and r['coverage_satisfied'] and r['header_matches_explicit_order'] and r['row_count_matches'])
  header,expected,perm=independently_reconstruct(request);n=len(expected);c=len(header);need(1<=n<=128 and 1<=c<=64 and n==r['ordered_expected_rows']==r['received_rows'] and c==r['expected_columns']==r['received_columns'])
  need(globalmax<=n*c and typemax<=n*c and rowmax<=c and all(x['original_column']<c and x['max_same_type_changed']<=n and x['max_type_changed']<=n for x in policies))
  rec=request['ordered_request']['received'];decoded,_=call(root,I,dict(operation='decode',**rec))
  lines=rec['transport'].splitlines();need(rec['transport'].endswith('\n'));rh=lines[0].split(',');rr=[l.split(',') for l in lines[1:]]
  need(rh==header and len(rr)==len(expected) and all(len(a)==len(b)==c for a,b in zip(expected,rr)))
  actual_table=dict(headers=[token(x) for x in rh],rows=[[token(x) for x in row] for row in rr]);need(canon(actual_table)==canon(decoded))
  counts=dict(unchanged=0,same_type_changed=0,type_changed=0);cols=[Counter() for _ in range(c)];row_counts=[]
  for a,b in zip(expected,rr):
   changes=0
   for j,(left,right) in enumerate(zip(a,b)):
    x,y=token(left),token(right);label='unchanged' if left==right else 'same_type_changed' if type(x) is type(y) else 'type_changed';counts[label]+=1;cols[perm[j]][label]+=1;changes+=label!='unchanged'
   row_counts.append(changes)
  need(counts==r['cell_counts'] and sum(counts.values())==n*c and sum(row_counts)==counts['same_type_changed']+counts['type_changed'] and sum(x==0 for x in row_counts)==r['equal_rows'] and sum(x>0 for x in row_counts)==r['changed_rows'])
  need(all(sum(col[k] for col in cols)==counts[k] for k in counts) and all(sum(col.values())==n for col in cols))
  result=[]
  for x in policies:
   col=cols[x['original_column']];a,b=col['same_type_changed'],col['type_changed'];ok=a<=x['max_same_type_changed'] and b<=x['max_type_changed']
   result.append(dict(same_type_changed=a,type_changed=b,budget_pass=ok))
  g=sum(row_counts)<=globalmax;t=counts['type_changed']<=typemax;over=sum(x>rowmax for x in row_counts);rpass=not over
  out.update(quality_evaluated=True,quality_contract_satisfied=g and t and rpass and all(x['budget_pass'] for x in result),cell_counts=counts,maximum_changed_cells_in_row=max(row_counts),rows_exceeding_budget=over,global_changed_budget_pass=g,global_type_changed_budget_pass=t,row_budget_pass=rpass,column_policy_results=result)
  return out
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT);sys.stdout.buffer.write(canon(audit(parse(raw)))+b'\n');return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_RECEIVER_QUALITY"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
