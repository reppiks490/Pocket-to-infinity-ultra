"""Exact declared reverse cardinality contract over supplied unique complete parent keys."""
import collections,hashlib,json,math,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ('portable_lattice/l07/impact/impact_audit.py', 4535, '364178b84fddee41584208f270b2ee88ccd272fb569ffc7ca5d12ec2f9983306'),
 ('portable_lattice/l07/foreign_key_audit.py', 5004, '38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'),
)
B_MODULE='portable_lattice.l07.impact.impact_audit'
MAX_IN=1048576+4096;MAX_OUT=262144
STATES=('valid','ambiguous','orphan','absent','null')
CATEGORIES=('not_present','unqualified_duplicate','below','within','above')
class PinError(ValueError):pass
def check(x):
 if not x:raise ValueError('INVALID_REVERSE_CARDINALITY_CONTRACT')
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
 r=subprocess.run([sys.executable,'-B','-s','-m',B_MODULE],input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=120)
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
def summarize(by,cc,receipt,lo,hi):
 # Only valid observed supplied child *rows* count against a unique complete
 # parent key. Neither duplicate target group nor incomplete source is assigned.
 counts=collections.Counter(k for k,row in cc if row['status']=='valid')
 domain={k:'unqualified_duplicate' if len(indices)>1 else 'below' if counts[k]<lo else 'above' if counts[k]>hi else 'within' for k,indices in by.items()}
 degrees=collections.Counter(str(counts[k]) for k in by if len(by[k])==1)
 outcomes={s:sum(v==s for v in domain.values()) for s in CATEGORIES[2:]}
 pc=receipt['counts']['parents'];ch=receipt['counts']['children']
 check(sum(degrees.values())==sum(outcomes.values())==pc['unique'])
 check(sum(int(k)*n for k,n in degrees.items())==sum(counts.values())==ch['valid'])
 unresolved_parents=pc['duplicate']+pc['absent']+pc['null']
 unresolved_children=sum(ch[s] for s in STATES[1:])
 label='violated_on_qualified_domain' if outcomes['below'] or outcomes['above'] else 'withheld_unqualified_rows' if unresolved_parents or unresolved_children else 'empty_qualified_domain' if not pc['unique'] else 'satisfied_on_supplied_domain'
 return dict(qualification=label,qualified_unique_parent_keys=pc['unique'],unqualified_parent_rows=unresolved_parents,unqualified_child_rows=unresolved_children,parent_counts=pc,child_counts=ch,distinct_complete_keys=len(by),duplicate_complete_key_groups=sum(len(v)>1 for v in by.values()),degree_histogram=dict(degrees),contract_counts=outcomes,valid_reference_rows=ch['valid']),domain
def audit(req):
 keys(req,('impact_request','impact_stdout_sha256','min_observed_valid_references','max_observed_valid_references'))
 q=req['impact_request'];bp=pin(req['impact_stdout_sha256'])
 lo,hi=req['min_observed_valid_references'],req['max_observed_valid_references']
 check(type(lo) is int and type(hi) is int and 0<=lo<=hi<=256)
 keys(q,('parents_before','parents_after','children','parent_keys','child_keys'));pk=q['parent_keys'];ck=q['child_keys'];check(type(pk) is list and type(ck) is list and 1<=len(pk)==len(ck)<=8)
 check(all(type(k) is str and k.strip() for k in pk+ck) and len(set(pk))==len(pk) and len(set(ck))==len(ck))
 b,a,c=q['parents_before'],q['parents_after'],q['children'];check(all(type(x) is list and len(x)<=256 for x in (b,a,c)))
 check(len(cj(q))<=1048576 and all(type(r) is dict and len(r)<=64 for rows in (b,a,c) for r in rows))
 saved=preflight()
 with tempfile.TemporaryDirectory(prefix='l07-reverse-contract-') as td:
  root=Path(td)
  for rel,raw in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
  impact=run(root,q,bp)
 check(impact['schema']=='pocket-lattice-l07-impact-v1' and impact['input_sha256']=={k:sha(cj(q[k])) for k in sorted(q)})
 br,bd,bc=direct_fk(b,c,pk,ck);ar,ad,ac=direct_fk(a,c,pk,ck)
 check(impact['before']==dict(sha256=sha(cj(br)),receipt=br) and impact['after']==dict(sha256=sha(cj(ar)),receipt=ar))
 ix={x:{y:[] for y in STATES} for x in STATES};changed=[]
 for i,((_,l),(_,r)) in enumerate(zip(bc,ac)):
  x,y=l['status'],r['status'];ix[x][y].append(i)
  if x!=y:changed.append(i)
 m={x:{y:len(v) for y,v in z.items()} for x,z in ix.items()}
 check(impact['indices']==ix and impact['matrix']==m and impact['changed_indices']==changed and impact['counts']==dict(children=len(c),changed=len(changed),unchanged=len(c)-len(changed)))
 before,left=summarize(bd,bc,br,lo,hi);after,right=summarize(ad,ac,ar,lo,hi)
 matrix={x:{y:0 for y in CATEGORIES} for x in CATEGORIES}
 for k in left.keys()|right.keys():matrix[left.get(k,'not_present')][right.get(k,'not_present')]+=1
 check(sum(sum(x.values()) for x in matrix.values())==len(left.keys()|right.keys()) and matrix['not_present']['not_present']==0)
 for s in CATEGORIES[1:]:
  check(sum(matrix[s].values())==sum(v==s for v in left.values()) and sum(matrix[x][s] for x in CATEGORIES)==sum(v==s for v in right.values()))
 return dict(schema='pocket.lattice.l07.reverse_cardinality_contract.v1',request_sha256=sha(cj(req)),impact_stdout_sha256=bp,key_arity=len(pk),fixed_children_count=len(c),min_observed_valid_references=lo,max_observed_valid_references=hi,before=before,after=after,domain_transition=matrix,original_fk_transition=m,scope='Caller-declared count interval on supplied unique complete typed key groups only. Repeated valid reference rows count repeatedly. No identity, inferred contract, external completeness, join, selection or repair.',actual_identity_inferred=False,repair_selected=False,external_completeness_verified=False)
def main():
 try:
  check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_IN+1);check(len(raw)<=MAX_IN);q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no)
  out=cj(audit(q))+b'\n';check(len(out)<=MAX_OUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,OSError,RecursionError,UnicodeError,subprocess.SubprocessError):print('{"error":"INVALID_REVERSE_CARDINALITY_CONTRACT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
