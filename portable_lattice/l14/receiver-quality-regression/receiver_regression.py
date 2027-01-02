"""Exact paired receiver quality regression on caller-fixed proof and coordinate order."""
import base64,hashlib,json,math,os,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
I='portable_lattice/l14/inert_table.py';M='portable_lattice/l14/receiver-quality-contract/quality_contract.py'
PINS=(('portable_lattice/l14/inert_table.py', 6389, 'fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a'), ('portable_lattice/l14/range-proof/range_proof.py', 9284, 'aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114'), ('portable_lattice/l14/multi-range-proof/multi_range.py', 7075, '95fa929a0c64867fbe11ec35fd4ad1eeb345ffd253e1c43c950b64c4ac267181'), ('portable_lattice/l14/detached-group-admission/detached_group_admission.py', 10624, 'a87858fa4d7954bad49337706eb7d2c7f3d3c8fe337574fc6cbc79d66cbf28d4'), ('portable_lattice/l14/detached-coverage-admission/coverage_admission.py', 9485, '054db209e1101afc8b599f3775aa8751a5284b956a56ef713240e2f37c0268e6'), ('portable_lattice/l14/ordered-transport-admission/ordered_transport.py', 7358, '3ccbe3614feab98a44e9569f3ba65c8353985b7f6c804b438c7b5276714b127a'), ('portable_lattice/l14/explicit-column-transport-admission/column_admission.py', 10052, 'c93dd409cda41b19535c9deefd59d4f9d942d73fa4dd3c63c4f192f347f17d87'), ('portable_lattice/l14/receiver-quality-contract/quality_contract.py', 9535, '246a7feaecc5b833fff09dad43773f037119cb512e9924bb112724708f0081b9'))
M_LIMIT=6*1024*1024+8192
LIMIT=2*M_LIMIT+4096
class PinError(ValueError):pass
def need(v):
 if not v:raise ValueError('INVALID_RECEIVER_REGRESSION')
def exact(x,k):need(type(x) is dict and set(x)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=312 and s!='-0');return int(s)
def real(s):need(len(s)<=312);v=float(s);need(math.isfinite(v));return v
def no(_):raise ValueError('INVALID_RECEIVER_REGRESSION')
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
LABELS=('unchanged','same_type_changed','type_changed')
FLAGS=('global_changed_budget_pass','global_type_changed_budget_pass','row_budget_pass')
TRANS={('met','met'):'stable_met',('not_met','not_met'):'stable_not_met',('withheld','withheld'):'stable_withheld',('met','not_met'):'definite_regression',('not_met','met'):'definite_recovery',('met','withheld'):'became_withheld_from_met',('not_met','withheld'):'became_withheld_from_not_met',('withheld','met'):'newly_met',('withheld','not_met'):'newly_not_met'}
def state(x):need(type(x) is bool or x is None);return 'withheld' if x is None else 'met' if x else 'not_met'
def transition(a,b):return TRANS[state(a),state(b)]
def aligned(q):
 exact(q,('column_request','column_stdout_sha256','max_changed_cells','max_type_changed_cells','max_changed_cells_per_row','column_limits'))
 c=q['column_request'];exact(c,('ordered_request','ordered_stdout_sha256','received_column_order'))
 r=c['ordered_request'];exact(r,('coverage','ordered_expected_ordinals','received'))
 return dict(coverage=r['coverage'],ordered_expected_ordinals=r['ordered_expected_ordinals'],received_column_order=c['received_column_order'],**{k:q[k] for k in ('max_changed_cells','max_type_changed_cells','max_changed_cells_per_row','column_limits')})
def classification(x,y):
 return 'unchanged' if x==y else 'same_type_changed' if type(token(x)) is type(token(y)) else 'type_changed'
def side(root,w):
 exact(w,('request','stdout_sha256'));q=w['request'];h=w['stdout_sha256']
 need(type(h) is str and re.fullmatch('[0-9a-f]{64}',h) is not None and len(canon(q))<=M_LIMIT)
 r,raw=call(root,M,q)
 need(sha(raw)==h and r['schema']=='pocket.lattice.l14.receiver_quality_contract.v1' and r['input_sha256']==sha(canon(q)) and r['column_stdout_sha256']==q['column_stdout_sha256'])
 need(all(r[k] is False for k in ('source_authenticity_verified','ordinal_identity_authenticated','raw_tokens_disclosed','thresholds_inferred','repair_performed','actual_sharing_performed','authorization_granted')))
 report={k:r[k] for k in ('column_admission_status','quality_evaluated','quality_contract_satisfied','cell_counts','maximum_changed_cells_in_row','rows_exceeding_budget',*FLAGS,'column_policy_results')}
 if r['column_admission_status'] in ('coverage_withheld','header_mismatch','row_count_mismatch'):
  need(r['quality_evaluated'] is False and all(report[k] is None for k in ('quality_contract_satisfied','cell_counts','maximum_changed_cells_in_row','rows_exceeding_budget',*FLAGS,'column_policy_results')))
  return report,None
 need(r['quality_evaluated'] is True and r['column_admission_status'] in ('identity_match','explicit_permutation_match','content_mismatch'))
 request=q['column_request'];header,expected,perm=independently_reconstruct(request);n=len(expected);c=len(header);need(1<=n<=128 and 1<=c<=64)
 rec=request['ordered_request']['received'];decoded,_=call(root,I,dict(operation='decode',**rec))
 lines=rec['transport'].splitlines();need(rec['transport'].endswith('\n'));rh=lines[0].split(',');rr=[l.split(',') for l in lines[1:]]
 need(rh==header and len(rr)==len(expected) and all(len(a)==len(b)==c for a,b in zip(expected,rr)))
 table=dict(headers=[token(x) for x in rh],rows=[[token(x) for x in row] for row in rr]);need(canon(table)==canon(decoded))
 counts=dict.fromkeys(LABELS,0);cols=[Counter() for _ in range(c)];row_counts=[];classes=[]
 for left,right in zip(expected,rr):
  labels=[classification(a,b) for a,b in zip(left,right)];classes.append(labels);row_counts.append(sum(k!='unchanged' for k in labels))
  for j,k in enumerate(labels):counts[k]+=1;cols[perm[j]][k]+=1
 need(counts==r['cell_counts'] and sum(counts.values())==n*c and sum(row_counts)==counts['same_type_changed']+counts['type_changed'])
 need(all(sum(col[k] for col in cols)==counts[k] for k in counts) and all(sum(col.values())==n for col in cols))
 pol=[]
 for x in q['column_limits']:
  col=cols[x['original_column']];a,b=col['same_type_changed'],col['type_changed'];pol.append(dict(same_type_changed=a,type_changed=b,budget_pass=a<=x['max_same_type_changed'] and b<=x['max_type_changed']))
 g=sum(row_counts)<=q['max_changed_cells'];t=counts['type_changed']<=q['max_type_changed_cells'];over=sum(x>q['max_changed_cells_per_row'] for x in row_counts);rp=not over
 need(r['column_policy_results']==pol and r['maximum_changed_cells_in_row']==max(row_counts) and r['rows_exceeding_budget']==over and r['global_changed_budget_pass'] is g and r['global_type_changed_budget_pass'] is t and r['row_budget_pass'] is rp and r['quality_contract_satisfied'] is (g and t and rp and all(x['budget_pass'] for x in pol)))
 return report,(expected,rr,classes)
def audit(q):
 exact(q,('before','after'));need(len(canon(q))<=LIMIT)
 for k in ('before','after'):exact(q[k],('request','stdout_sha256'))
 a,b=q['before']['request'],q['after']['request'];need(canon(aligned(a))==canon(aligned(b)))
 held=sources()
 with tempfile.TemporaryDirectory(prefix='l14-receiver-regression-') as t:
  root=Path(t)
  for path,raw in held:
   p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
  ar,aa=side(root,q['before']);br,bb=side(root,q['after'])
  for path,raw in held:need((root/path).read_bytes()==raw)
 p=len(a['column_limits'])
 def policies(r):return [None]*p if r['column_policy_results'] is None else [x['budget_pass'] for x in r['column_policy_results']]
 ap,bp=policies(ar),policies(br);need(len(ap)==len(bp)==p)
 bt={k:transition(ar[k],br[k]) for k in FLAGS};bt['protected_columns']=[transition(x,y) for x,y in zip(ap,bp)]
 matrix=None;turnover=None
 if aa is not None and bb is not None:
  ex,ax,ac=aa;ey,bx,bc=bb;need(canon(ex)==canon(ey) and len(ax)==len(bx))
  matrix={a:{b:0 for b in LABELS} for a in LABELS};same=diff=0
  for u,v,lr,rr in zip(ac,bc,ax,bx):
   need(len(u)==len(v)==len(lr)==len(rr))
   for x,y,a,b in zip(u,v,lr,rr):
    matrix[x][y]+=1
    if x!='unchanged' and y!='unchanged':
     if a==b:same+=1
     else:diff+=1
  need(all(sum(matrix[x].values())==ar['cell_counts'][x] for x in LABELS) and all(sum(matrix[x][y] for x in LABELS)==br['cell_counts'][y] for y in LABELS))
  start=sum(matrix['unchanged'][y] for y in LABELS[1:]);clear=sum(matrix[x]['unchanged'] for x in LABELS[1:]);persist=sum(matrix[x][y] for x in LABELS[1:] for y in LABELS[1:]);need(persist==same+diff)
  turnover=dict(newly_changed=start,cleared=clear,persistently_changed=persist,persistently_changed_same_received_token=same,persistently_changed_different_received_token=diff,stable_unchanged=matrix['unchanged']['unchanged'])
 return dict(schema='pocket.lattice.l14.receiver_quality_regression.v1',scope='Two supplied receptions of identical caller-selected original proof, order, permutation and budgets. Typed coordinate differences only when both independently comparable; not actual identity, quality authorization, sharing or repair.',request_sha256=sha(canon(q)),before_stdout_sha256=q['before']['stdout_sha256'],after_stdout_sha256=q['after']['stdout_sha256'],before=ar,after=br,overall_transition=transition(ar['quality_contract_satisfied'],br['quality_contract_satisfied']),budget_transitions=bt,cell_transition_matrix=matrix,coordinate_turnover=turnover,source_authenticity_verified=False,ordinal_identity_authenticated=False,raw_tokens_disclosed=False,repair_performed=False,actual_sharing_performed=False,authorization_granted=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT);b=canon(audit(parse(raw)))+b'\n';need(len(b)<=262144);sys.stdout.buffer.write(b);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_RECEIVER_REGRESSION"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
