"""Fixed common-graph joint declared nomination policy coverage contract."""
import collections,hashlib,heapq,json,math,os,re,subprocess,sys,tempfile
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l17/declared-path-evidence-contract/path_contract.py', 8964, 'a2f86921b55c32a5810db4088fa363d4ede00c8418c0711014520f34c3f7bb17'), ('portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py', 10073, 'dc23247642c53e2cd1565cf4dd1751e11ddaa86c0f28acb4bda10b128a535721'), ('portable_lattice/l17/provenance_dag.py', 8332, 'ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6'), ('portable_lattice/l07/foreign_key_audit.py', 5004, '38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'))
G='portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py'
G4='portable_lattice/l17/declared-path-evidence-contract/path_contract.py'
MAX_INPUT=3*1048576+4096
MASKS=('all_checked_pass','failure_only','unreviewed_only','failure_and_unreviewed')
STATES={'checked_pass':0,'checked_fail':1,'unreviewed':2}
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError('INVALID_PARALLEL_NOMINATION')
def exact(x,k):need(type(x) is dict and set(x)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(canon(x))
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=17 and s!='-0');return int(s)
def real(s):need(len(s)<=512);x=float(s);need(math.isfinite(x));return x
def no(_):raise ValueError('INVALID_PARALLEL_NOMINATION')
def parse(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no)
def pin(v):need(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None);return v
def fraction(v,positive=False):
 exact(v,('numerator','denominator'));a,b=v['numerator'],v['denominator'];need(type(a) is int and type(b) is int and 0<=a<=b<=10**9 and b>0 and (not positive or a>0));return a,b
def ratio(a,n):
 if not n:return None
 f=Fraction(a,n);return dict(numerator=str(f.numerator),denominator=str(f.denominator))
def clause(lo,hi,n,f):
 a,b=f;need(0<=lo<=hi<=n)
 st='withheld' if not n else 'met' if lo*b>=n*a else 'not_met' if hi*b<n*a else 'withheld'
 return dict(known_count=str(lo),evidence_ceiling_count=str(hi),known_fraction=ratio(lo,n),evidence_ceiling_fraction=ratio(hi,n),disposition=st)
def pinned():
 saved=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if any(z.is_symlink() for z in (p,*p.parents) if ROOT in (z,*z.parents)):raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  saved.append((rel,b))
 return saved
def actual(root,path,q,limit):
 need(path in (G,G4) and len(canon(q))<=limit)
 z=subprocess.run([sys.executable,'-I','-B',str(root/path)],input=canon(q),cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},capture_output=True,timeout=180)
 need(z.returncode==0 and not z.stderr and len(z.stdout)<=1048576)
 r=parse(z.stdout);need(canon(r)+b'\n'==z.stdout);return r,z.stdout
def tkey(x):return tuple(x[k] for k in ('parent_dataset_id','step_id','child_dataset_id'))
def engine(q,g,sets):
 ids={x['dataset_id'] for x in q['graph']['datasets']};source,target=q['source_dataset_id'],q['target_dataset_id'];need(2<=len(ids)<=32 and source in ids and target in ids and source!=target)
 ts={(p,s['step_id'],c) for s in q['graph']['steps'] for p in s['inputs'] for c in s['outputs']};need(len(ts)<=128 and len(ts)==g['transition_count'])
 st={tkey(x):x['path_status'] for x in g['transition_statuses']};need(set(st)==ts and len(st)==len(g['transition_statuses']) and all(x in STATES for x in st.values()))
 union=sorted(set().union(*(set(a) for a in sets)));need(len(union)<=8 and set(union)<=ts);bits={t:1<<i for i,t in enumerate(union)}
 adj=collections.defaultdict(list);ind=dict.fromkeys(ids,0)
 for t in sorted(ts):adj[t[0]].append(t);ind[t[2]]+=1
 todo=[x for x in ids if ind[x]==0];heapq.heapify(todo);order=[]
 while todo:
  x=heapq.heappop(todo);order.append(x)
  for _,_,c in adj[x]:
   ind[c]-=1
   if not ind[c]:heapq.heappush(todo,c)
 need(len(order)==len(ids))
 dp={x:collections.Counter() for x in ids};dp[source][0,0]=1
 pathcounts=collections.Counter({source:1})
 for x in order:
  need(len(dp[x])<=1024)
  if x==target:continue
  for t in adj[x]:
   y=t[2];pathcounts[y]+=pathcounts[x]
   for (m,k),n in dp[x].items():dp[y][m|bits.get(t,0),k|STATES[st[t]]]+=n
 found=dp[target];total=pathcounts[target];quality={k:str(sum(n for (m,j),n in found.items() if j==i)) for i,k in enumerate(MASKS)}
 need(sum(found.values())==total and g['all_declared_path_count']==str(total) and g['path_counts']==quality)
 return st,bits,found,total,quality
def verify_policy(policy,r,ns,bits,found,total,quality,i):
 # Projection of union membership to each policy's original nomination order.
 exact_mask=collections.Counter()
 for (mask,k),count in found.items():
  sub=sum(1<<j for j,t in enumerate(ns) if mask&bits[t]);exact_mask[sub,k]+=count
 want=[dict(nomination_mask=m,graph_evidence_class=MASKS[k],path_count=str(n)) for (m,k),n in sorted(exact_mask.items()) if n]
 need(r['anonymous_path_mask_partition']==want and r['declared_path_count']==str(total) and r['graph_path_counts']==quality and r['no_declared_path'] is (total==0))
 return dict(policy_ordinal=i,stdout_sha256=policy['stdout_sha256'],overall_disposition=r['overall_disposition'],all_checked_pass=r['all_checked_pass'],any_nominated_check=r['any_nominated_check'],nominations=r['nominations'])
def audit(v):
 exact(v,('policies','minimum_covering_policies_per_path','min_path_fraction'));need(len(canon(v))<=MAX_INPUT)
 policies=v['policies'];k=v['minimum_covering_policies_per_path'];f=fraction(v['min_path_fraction'])
 need(type(policies) is list and 2<=len(policies)<=3 and type(k) is int and 1<=k<=len(policies))
 common=None;receipt=None;sets=[]
 for w in policies:
  exact(w,('request','stdout_sha256'));pin(w['stdout_sha256']);q=w['request']
  exact(q,('graph_request','graph_receipt_sha256','nominations','min_all_checked_pass_fraction','min_any_nominated_checked_pass_fraction'))
  pin(q['graph_receipt_sha256']);fraction(q['min_all_checked_pass_fraction']);fraction(q['min_any_nominated_checked_pass_fraction'])
  if common is None:common=q['graph_request'];receipt=q['graph_receipt_sha256']
  need(canon(common)==canon(q['graph_request']) and receipt==q['graph_receipt_sha256'])
  ns=q['nominations'];need(type(ns) is list and 1<=len(ns)<=4);ts=[]
  for z in ns:
   exact(z,('parent_dataset_id','step_id','child_dataset_id','min_traversal_fraction'));t=tkey(z);need(all(type(a) is str for a in t) and t not in ts);fraction(z['min_traversal_fraction'],True);ts.append(t)
  need(all(set(ts)!=set(x) for x in sets));sets.append(ts)
 need(len(set().union(*(set(x) for x in sets)))<=8)
 saved=pinned();reports=[]
 with tempfile.TemporaryDirectory(prefix='l17-parallel-nomination-') as tmp:
  root=Path(tmp)
  for rel,b in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  g,_=actual(root,G,common,524288);need(digest(g)==receipt and g['input_sha256']==digest(common) and g['schema']=='pocket.lattice.l17.relationship_path_integrity.v1')
  need(all(g[key] is False for key in ('graph_modified','source_truth_verified','actual_lineage_verified','raw_rows_disclosed','actual_execution_performed')))
  for w in policies:
   r,raw=actual(root,G4,w['request'],1048576)
   need(sha(raw)==w['stdout_sha256'] and r['request_sha256']==digest(w['request']) and r['graph_receipt_sha256']==receipt and r['schema']=='pocket.lattice.l17.declared_path_evidence_contract.v1')
   need(all(r[a] is False for a in ('actual_lineage_verified','authorization_granted','route_selected','action_performed','raw_ids_emitted')))
   reports.append(r)
  for rel,b in saved:need((root/rel).read_bytes()==b)
 st,bits,found,total,quality=engine(common,g,sets)
 output=[verify_policy(w,r,ns,bits,found,total,quality,i) for i,(w,r,ns) in enumerate(zip(policies,reports,sets),1)]
 bitsets=[(sum(bits[t] for t in ns),sum(bits[t] for t in ns if st[t]=='checked_pass'),sum(bits[t] for t in ns if st[t]!='checked_fail')) for ns in sets]
 hist=collections.Counter()
 for (mask,kind),count in found.items():
  s=sum(bool(mask&x) for x,_,_ in bitsets);lo=sum(bool(mask&y) for _,y,_ in bitsets);hi=sum(bool(mask&z) for _,_,z in bitsets)
  need(0<=lo<=hi<=s<=len(sets));hist[s,lo,hi,kind]+=count
 need(sum(hist.values())==total)
 lower=sum(n for (s,lo,hi,c),n in hist.items() if lo>=k);upper=sum(n for (s,lo,hi,c),n in hist.items() if hi>=k)
 structural=sum(n for (s,lo,hi,c),n in hist.items() if s>=k);uncovered=sum(n for (s,lo,hi,c),n in hist.items() if not s)
 need(0<=lower<=upper<=structural<=total and uncovered<=total-structural)
 matr={name:{'known_supported':'0','withheld':'0','known_excluded':'0'} for name in MASKS}
 for i,name in enumerate(MASKS):
  a=sum(n for (s,lo,hi,c),n in hist.items() if c==i and lo>=k);b=sum(n for (s,lo,hi,c),n in hist.items() if c==i and lo<k<=hi);d=sum(n for (s,lo,hi,c),n in hist.items() if c==i and hi<k)
  need(a+b+d==int(quality[name]));matr[name]=dict(known_supported=str(a),withheld=str(b),known_excluded=str(d))
 need(sum(int(z['known_supported']) for z in matr.values())==lower and sum(int(z['withheld']) for z in matr.values())==upper-lower and sum(int(z['known_excluded']) for z in matr.values())==total-upper)
 return dict(schema='pocket.lattice.l17.parallel_nomination_coverage_contract.v1',scope='Distinct explicitly supplied nomination policy sets on one exact declared graph; counts of covering policies, not independent corroboration or actual lineage. Evidence ceiling conservative not actual validation or route selection.',request_sha256=digest(v),graph_receipt_sha256=receipt,declared_path_count=str(total),graph_path_counts=quality,policies=output,minimum_covering_policies_per_path=k,min_path_fraction=v['min_path_fraction'],joint_support=clause(lower,upper,total,f),structurally_uncovered_paths=str(uncovered),structurally_insufficient_paths=str(total-structural),known_excluded_paths=str(total-upper),withheld_paths=str(upper-lower),known_supported_paths=str(lower),full_graph_quality_partition=matr,anonymous_policy_count_partition=[dict(structural_policy_count=s,known_policy_count=lo,ceiling_policy_count=hi,graph_evidence_class=MASKS[c],path_count=str(n)) for (s,lo,hi,c),n in sorted(hist.items())],no_declared_path=not bool(total),independent_corroboration_verified=False,actual_lineage_verified=False,authorization_granted=False,route_selected=False,action_performed=False,raw_ids_emitted=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT);b=canon(audit(parse(raw)))+b'\n';need(len(b)<=262144);sys.stdout.buffer.write(b);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_PARALLEL_NOMINATION"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
