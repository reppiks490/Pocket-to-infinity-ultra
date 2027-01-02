"""Exact typed key-projection support drift on explicit fixed-child snapshots."""
import collections,hashlib,json,math,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ('portable_lattice/l07/impact/impact_audit.py', 4535, '364178b84fddee41584208f270b2ee88ccd272fb569ffc7ca5d12ec2f9983306'),
 ('portable_lattice/l07/foreign_key_audit.py', 5004, '38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'),
 ('portable_lattice/l01/schema_drift.py', 6188, 'ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9'),
)
B_MODULE='portable_lattice.l07.impact.impact_audit';L01=PINS[2][0]
MAX_IN=1048576+4096;MAX_OUT=262144
STATES=('valid','ambiguous','orphan','absent','null')
DIAG=('valid','ambiguous','absent','null','orphan_no_complete_parent','orphan_component_unsupported','orphan_combination_only')
class PinError(ValueError):pass
def check(x):
 if not x:raise ValueError('INVALID_KEY_PROJECTION_SUPPORT')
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
def run(root,kind,q,p):
 raw=cj(q);check(len(raw)<=1048576)
 # B is an immutable namespace module importing its exact staged FK source.
 # The stage has only three reviewed original paths; user site disabled,
 # environment reduced and cwd the private stage, never caller-selected.
 argv=[sys.executable,'-B','-s','-m',B_MODULE] if kind=='impact' else [sys.executable,'-I','-B',str(root/L01)]
 r=subprocess.run(argv,input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=120)
 check(r.returncode==0 and not r.stderr and len(r.stdout)<=1048576 and sha(r.stdout)==pin(p));v=json.loads(r.stdout)
 expect=cj(v)+b'\n' if kind=='impact' else json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False).encode('ascii')+b'\n'
 check(r.stdout==expect);return v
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
def schema_projection(rows,pk):return [{f'pos{i}':r[k] for i,k in enumerate(pk) if k in r} for r in rows]
def shape_expected(b,a,n):
 empty='uncomparable_empty_snapshot';bn,an=len(b),len(a);comp=bool(bn and an);fields=[]
 def snap(rows,k):
  ts=collections.Counter({});labels={bool:'boolean',int:'integer',float:'real',str:'string',type(None):'null'}
  for r in rows:
   if k in r:ts[labels[type(r[k])]]+=1
  p=sum(ts.values());return dict(present=p,absent=len(rows)-p,null=ts.get('null',0),types={l:v for l,v in ts.items() if l!='null'},required_observed=(p==len(rows) if rows else None))
 def change(x,y):return empty if not comp else 'increased' if y*bn>x*an else 'decreased' if y*bn<x*an else 'unchanged'
 never=[]
 for i in range(n):
  k=f'pos{i}';l,r=snap(b,k),snap(a,k)
  if not l['present'] and not r['present']:never.append(i);continue
  lt,rt=set(l['types']),set(r['types'])
  fields.append(dict(field=k,before=l,after=r,presence_change=empty if not comp else 'introduced' if not l['present'] else 'removed' if not r['present'] else 'observed_on_both_sides',types_added=sorted(rt-lt) if comp else [],types_removed=sorted(lt-rt) if comp else [],absent_rate_change=change(l['absent'],r['absent']),null_rate_change=change(l['null'],r['null'])))
 return dict(schema='pocket.lattice.l01.observed_schema_drift.v1',observation_only=True,rows_before=bn,rows_after=an,comparison_available=comp,fields=fields),never
def projections(domain,cc,n,receipt):
 # Use only complete nonnull parent keys. Duplicate typed tuples count once
 # for mathematical support, while actual FK ambiguity remains untouched.
 masks=range(1,1<<n);positions={m:tuple(i for i in range(n) if m&(1<<i)) for m in masks}
 def proj(key,m):return tuple(key[i] for i in positions[m])
 supported={m:{proj(k,m) for k in domain} for m in masks} if domain else {}
 min_hist=collections.Counter();mask_hist=collections.Counter();size_hist=collections.Counter();diagnosis=[];counts=collections.Counter()
 for k,r in cc:
  status=r['status']
  if status!='orphan':category=status
  elif not domain:category='orphan_no_complete_parent'
  else:
   miss={m for m in masks if proj(k,m) not in supported[m]}
   # A nonempty unsupported subset is inclusion-minimal iff every proper
   # immediate predecessor is supported (empty is supported by nonempty domain).
   minimal=[m for m in sorted(miss) if all((m^(1<<i)) not in miss for i in positions[m])]
   check((1<<n)-1 in miss and minimal)
   mn=min(m.bit_count() for m in minimal);category='orphan_component_unsupported' if mn==1 else 'orphan_combination_only'
   min_hist[str(mn)]+=1
   for m in minimal:mask_hist[str(m)]+=1;size_hist[str(m.bit_count())]+=1
  diagnosis.append(category);counts[category]+=1
 pc=receipt['counts']['parents'];check(sum(counts.values())==len(cc) and sum(counts[x] for x in DIAG[4:])==receipt['counts']['children']['orphan'])
 return dict(diagnosis={s:counts[s] for s in DIAG},orphan_count=receipt['counts']['children']['orphan'],complete_parent_rows=pc['unique']+pc['duplicate'],distinct_complete_parent_keys=len(domain),incomplete_parent_absent=pc['absent'],incomplete_parent_null=pc['null'],minimum_size_histogram=dict(min_hist),minimal_unsupported_mask_histogram=dict(mask_hist),minimal_subset_size_histogram=dict(size_hist)),diagnosis
def audit(req):
 keys(req,('impact_request','impact_stdout_sha256','parent_key_schema_stdout_sha256'));q=req['impact_request'];bp=pin(req['impact_stdout_sha256']);sp=pin(req['parent_key_schema_stdout_sha256'])
 keys(q,('parents_before','parents_after','children','parent_keys','child_keys'));pk=q['parent_keys'];ck=q['child_keys'];check(type(pk) is list and type(ck) is list and 1<=len(pk)==len(ck)<=8)
 check(all(type(k) is str and k.strip() for k in pk+ck) and len(set(pk))==len(pk) and len(set(ck))==len(ck))
 b,a,c=q['parents_before'],q['parents_after'],q['children'];check(all(type(x) is list and len(x)<=256 for x in (b,a,c)))
 check(len(cj(q))<=1048576 and all(type(r) is dict and len(r)<=64 for rows in (b,a,c) for r in rows))
 # L01 sees only literal parent key positions; full supplied B still validates every payload.
 projected=dict(before=schema_projection(b,pk),after=schema_projection(a,pk))
 saved=preflight()
 with tempfile.TemporaryDirectory(prefix='l07-projection-support-') as td:
  root=Path(td)
  for rel,raw in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
  impact=run(root,'impact',q,bp);schema=run(root,'schema',projected,sp)
 expected,never=shape_expected(projected['before'],projected['after'],len(pk));check(schema==expected)
 check(impact['schema']=='pocket-lattice-l07-impact-v1' and impact['input_sha256']=={k:sha(cj(q[k])) for k in sorted(q)})
 br,bd,bc=direct_fk(b,c,pk,ck);ar,ad,ac=direct_fk(a,c,pk,ck)
 check(impact['before']==dict(sha256=sha(cj(br)),receipt=br) and impact['after']==dict(sha256=sha(cj(ar)),receipt=ar))
 ix={x:{y:[] for y in STATES} for x in STATES};changed=[]
 for i,((_,l),(_,r)) in enumerate(zip(bc,ac)):
  x,y=l['status'],r['status'];ix[x][y].append(i)
  if x!=y:changed.append(i)
 m={x:{y:len(v) for y,v in z.items()} for x,z in ix.items()}
 check(impact['indices']==ix and impact['matrix']==m and impact['changed_indices']==changed and impact['counts']==dict(children=len(c),changed=len(changed),unchanged=len(c)-len(changed)))
 before,dx=projections(bd,bc,len(pk),br);after,dy=projections(ad,ac,len(pk),ar);dr={x:{y:0 for y in DIAG} for x in DIAG}
 for x,y in zip(dx,dy):dr[x][y]+=1
 check(sum(sum(v.values()) for v in dr.values())==len(c) and all(sum(dr[x].values())==before['diagnosis'][x] and sum(dr[y][x] for y in DIAG)==after['diagnosis'][x] for x in DIAG))
 return dict(schema='pocket.lattice.l07.key_projection_support_drift.v1',impact_stdout_sha256=bp,parent_key_schema_stdout_sha256=sp,key_arity=len(pk),fixed_children_count=len(c),parent_key_schema=schema,positions_never_observed=never,before=before,after=after,original_fk_transition=m,diagnostic_transition=dr,scope='Only complete nonnull typed parent tuple projections. Masks encode ordered component positions, not identities. Unsupported combination versus component domain diagnostic; no coercion, remap, join, repair, inference or source truth.',actual_identity_inferred=False,repair_selected=False)
def main():
 try:
  check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_IN+1);check(len(raw)<=MAX_IN);q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no)
  out=cj(audit(q))+b'\n';check(len(out)<=MAX_OUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,OSError,RecursionError,UnicodeError,subprocess.SubprocessError):print('{"error":"INVALID_KEY_PROJECTION_SUPPORT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
