"""Exact caller-specified parallel reference quality budgets on common supplied rows."""
import collections,hashlib,json,math,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ('portable_lattice/l07/foreign_key_audit.py', 5004, '38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'),
)
FK='portable_lattice/l07/foreign_key_audit.py'
MAX_IN=4*1048576+4096;MAX_OUT=262144
STATES=('valid','ambiguous','orphan','absent','null')
POLICIES=('allowed','violated','withheld')
class PinError(ValueError):pass
def check(x):
 if not x:raise ValueError('INVALID_PARALLEL_REFERENCE_CONTRACT')
def keys(x,k):check(type(x) is dict and set(x)==set(k))
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(v):check(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None);return v
def unique(pairs):
 d={}
 for k,v in pairs:check(k not in d);d[k]=v
 return d
def integer(s):check(len(s)<=17 and abs(int(s))<=(1<<53)-1);return int(s)
def real(s):
 check(len(s)<=128);v=float(s);check(math.isfinite(v));return v
def no(_):raise ValueError('nonfinite')
def typed(v):
 t=type(v)
 if t is bool:return ('bool',v)
 if t is int:check(abs(v)<=(1<<53)-1);return ('int',v)
 if t is float:check(math.isfinite(v));return ('float',v.hex())
 if t is str:return ('string',v)
 if v is None:return ('null',)
 raise ValueError('invalid scalar')
def preflight():
 out=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if any(z.is_symlink() for z in (p,*p.parents) if ROOT in (z,*z.parents)):raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  out.append((rel,b))
 return out
def run(root,q,p):
 raw=cj(q);check(len(raw)<=1048576)
 r=subprocess.run([sys.executable,'-I','-B',str(root/FK)],input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=120)
 check(r.returncode==0 and not r.stderr and len(r.stdout)<=1048576 and sha(r.stdout)==pin(p));v=json.loads(r.stdout)
 check(r.stdout==cj(v)+b'\n');return v
def classify(rows,ks):
 out=[]
 for i,r in enumerate(rows):
  check(type(r) is dict and len(r)<=64)
  absent=[j for j,k in enumerate(ks) if k not in r];null=[j for j,k in enumerate(ks) if k in r and r[k] is None]
  out.append((None,dict(index=i,status='absent' if absent else 'null',absent_positions=absent,null_positions=null)) if absent or null else (tuple(typed(r[k]) for k in ks),dict(index=i)))
 return out
def direct_fk(parents,children,pk,ck):
 pp=classify(parents,pk);cc=classify(children,ck);by=collections.defaultdict(list)
 for v,r in pp:
  if v is not None:by[v].append(r['index'])
 dup=[k for k,v in by.items() if len(v)>1];groups={k:i for i,k in enumerate(dup)}
 for k,r in pp:
  if k is not None:
   if k in groups:r.update(status='duplicate',group_id=groups[k])
   else:r['status']='unique'
 for k,r in cc:
  if k is not None:
   if k not in by:r['status']='orphan'
   elif k in groups:r.update(status='ambiguous',group_id=groups[k])
   else:r.update(status='valid',parent_index=by[k][0])
 p=[x for _,x in pp];c=[x for _,x in cc]
 def counts(rows,labels):return dict(input=len(rows),**{s:sum(x['status']==s for x in rows) for s in labels})
 out=dict(parent_keys=pk,child_keys=ck,parents=p,children=c,duplicate_parent_groups=[dict(group_id=groups[k],parent_indices=by[k]) for k in dup],counts=dict(parents=counts(p,('unique','duplicate','absent','null')),children=counts(c,STATES)))
 return out,by,cc
def budget(v):check(type(v) is int and 0<=v<=256);return v
def decision(n,maxn):return 'exceeded' if n>maxn else 'within_budget'
def audit(req):
 keys(req,('children','relationships','max_any_violating_rows','max_any_withheld_rows'))
 c=req['children'];rels=req['relationships'];jv=budget(req['max_any_violating_rows']);jw=budget(req['max_any_withheld_rows'])
 check(type(c) is list and len(c)<=256 and all(type(r) is dict and len(r)<=64 for r in c))
 check(type(rels) is list and 2<=len(rels)<=4)
 for q in rels:
  keys(q,('parents','parent_keys','child_keys','stdout_sha256','absent_policy','null_policy','max_violating_rows','max_withheld_rows'))
  pk=q['parent_keys'];ck=q['child_keys'];b=q['parents']
  check(type(pk) is list and type(ck) is list and 1<=len(pk)==len(ck)<=8 and all(type(k) is str and k.strip() for k in pk+ck) and len(set(pk))==len(pk) and len(set(ck))==len(ck))
  check(type(b) is list and len(b)<=256 and all(type(r) is dict and len(r)<=64 for r in b))
  pin(q['stdout_sha256']);check(q['absent_policy'] in POLICIES and q['null_policy'] in POLICIES)
  budget(q['max_violating_rows']);budget(q['max_withheld_rows'])
 saved=preflight();outputs=[];rm=[[0,0,0] for _ in c];bits=(1<<len(rels))-1
 with tempfile.TemporaryDirectory(prefix='l07-parallel-reference-') as td:
  root=Path(td)
  for rel,raw in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
  for i,q in enumerate(rels):
   p,pk,ck=q['parents'],q['parent_keys'],q['child_keys']
   actual=run(root,dict(parents=p,children=c,parent_keys=pk,child_keys=ck),q['stdout_sha256'])
   expect,_,cc=direct_fk(p,c,pk,ck);check(actual==expect)
   count=collections.Counter()
   for j,(_,row) in enumerate(cc):
    s=row['status'];check(s in STATES)
    t='valid' if s=='valid' else 'violated' if s=='orphan' else 'withheld' if s=='ambiguous' else q[s+'_policy']
    count[t]+=1
    if t!='valid':rm[j][('violated','withheld','allowed').index(t)]|=1<<i
   check(sum(count.values())==len(c) and count['valid']==actual['counts']['children']['valid'])
   outputs.append(dict(relationship_ordinal=i,stdout_sha256=q['stdout_sha256'],key_arity=len(pk),absent_policy=q['absent_policy'],null_policy=q['null_policy'],original_parent_counts=actual['counts']['parents'],original_child_counts=actual['counts']['children'],actual_valid_rows=count['valid'],violation_rows=count['violated'],withheld_rows=count['withheld'],allowed_nonapplicable_rows=count['allowed'],max_violating_rows=q['max_violating_rows'],max_withheld_rows=q['max_withheld_rows'],violation_budget_status=decision(count['violated'],q['max_violating_rows']),withheld_budget_status=decision(count['withheld'],q['max_withheld_rows'])))
 hist=collections.Counter(tuple(m) for m in rm);check(sum(hist.values())==len(c))
 for v,w,a in hist:
  check(not(v&w or v&a or w&a) and 0<=(v|w|a)<=bits)
 for i,r in enumerate(outputs):
  b=1<<i
  check(sum(n for (v,w,a),n in hist.items() if v&b)==r['violation_rows'] and sum(n for (v,w,a),n in hist.items() if w&b)==r['withheld_rows'] and sum(n for (v,w,a),n in hist.items() if a&b)==r['allowed_nonapplicable_rows'] and sum(n for (v,w,a),n in hist.items() if not (v|w|a)&b)==r['actual_valid_rows'])
 pairwise=[]
 for i in range(len(rels)):
  for j in range(i+1,len(rels)):
   x,y=1<<i,1<<j
   pairwise.append(dict(left_ordinal=i,right_ordinal=j,both_violation_rows=sum(n for (v,w,a),n in hist.items() if v&x and v&y),both_withheld_rows=sum(n for (v,w,a),n in hist.items() if w&x and w&y),left_violation_right_withheld_rows=sum(n for (v,w,a),n in hist.items() if v&x and w&y),right_violation_left_withheld_rows=sum(n for (v,w,a),n in hist.items() if v&y and w&x)))
 av=sum(n for (v,w,a),n in hist.items() if v);aw=sum(n for (v,w,a),n in hist.items() if w)
 both=sum(n for (v,w,a),n in hist.items() if v and w);onlyv=av-both;onlyw=aw-both;neither=len(c)-av-aw+both
 check(min(onlyv,onlyw,neither)>=0 and onlyv+onlyw+both+neither==len(c))
 jvs=decision(av,jv);jws=decision(aw,jw);exceeded=jvs=='exceeded' or jws=='exceeded' or any(r['violation_budget_status']=='exceeded' or r['withheld_budget_status']=='exceeded' for r in outputs)
 label='observed_budget_exceeded' if exceeded else 'withheld_within_budget' if aw else 'empty_supplied_rows' if not c else 'satisfied_on_supplied_budget'
 return dict(schema='pocket.lattice.l07.parallel_reference_quality_contract.v1',scope='Explicit ordered independent parallel relationship nominations on the same supplied rows; budgets count observed rows, not inferred real identities or policy fitness. Allowed absence/null is nonapplicable, never valid.',request_sha256=sha(cj(req)),supplied_child_rows=len(c),relationship_count=len(rels),relations=outputs,row_mask_counts=[dict(violation_mask=v,withheld_mask=w,allowed_mask=a,row_count=n) for (v,w,a),n in sorted(hist.items())],pairwise=pairwise,any_violation_rows=av,any_withheld_rows=aw,any_violation_and_withheld_rows=both,violation_only_rows=onlyv,withheld_only_rows=onlyw,neither_violation_nor_withheld_rows=neither,all_relationships_actual_valid_rows=hist[(0,0,0)],max_any_violating_rows=jv,max_any_withheld_rows=jw,joint_violation_budget_status=jvs,joint_withheld_budget_status=jws,qualification=label,actual_identity_inferred=False,repair_selected=False,external_completeness_verified=False)
def main():
 try:
  check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_IN+1);check(len(raw)<=MAX_IN);q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no);check(len(cj(q))<=MAX_IN)
  out=cj(audit(q))+b'\n';check(len(out)<=MAX_OUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,OSError,RecursionError,UnicodeError,subprocess.SubprocessError):print('{"error":"INVALID_PARALLEL_REFERENCE_CONTRACT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
