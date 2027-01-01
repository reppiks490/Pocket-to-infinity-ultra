"""Exact descriptive child/parent swap matrix over fixed parallel FK contracts."""
import collections,hashlib,json,math,os,re,subprocess,sys,tempfile
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l07/parallel-reference-quality-contract/parallel_contract.py',9583,'20078448f700808c1b3c82510594b53c18bfae30cffec1d0967832aa598c3daa'),('portable_lattice/l07/foreign_key_audit.py',5004,'38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'))
P=PINS[0][0];LIMIT=4*1048576+4096
CELLS=('c0p0','c0p1','c1p0','c1p1')
FIELDS=('parent_keys','child_keys','absent_policy','null_policy','max_violating_rows','max_withheld_rows')
GLOBAL=('any_violation_rows','any_withheld_rows','any_violation_and_withheld_rows','violation_only_rows','withheld_only_rows','neither_violation_nor_withheld_rows','all_relationships_actual_valid_rows')
LOCAL=('actual_valid_rows','violation_rows','withheld_rows','allowed_nonapplicable_rows')
PAIR=('both_violation_rows','both_withheld_rows','left_violation_right_withheld_rows','right_violation_left_withheld_rows')
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError('INVALID_REFERENCE_CHANGE_DECOMPOSITION')
def exact(x,k):need(type(x)is dict and set(x)==set(k))
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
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
 saved=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if any(x.is_symlink() for x in (p,*p.parents) if ROOT in (x,*x.parents)):raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  saved.append((rel,b))
 return saved
def actual(root,s):
 q=s['request'];raw=cj(q);need(len(raw)<=LIMIT)
 z=subprocess.run([sys.executable,'-I','-B',str(root/P)],input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=180)
 need(z.returncode==0 and not z.stderr and len(z.stdout)<=262144 and sha(z.stdout)==s['stdout_sha256'])
 r=parse(z.stdout);need(z.stdout==cj(r)+b'\n' and r['request_sha256']==sha(raw) and r['schema']=='pocket.lattice.l07.parallel_reference_quality_contract.v1')
 need(all(r[k] is False for k in ('actual_identity_inferred','repair_selected','external_completeness_verified')))
 return r
def atom(x):
 t=type(x);need(t in (bool,int,float,str))
 return (t,x.hex() if t is float else x)
def key(row,ks):
 if any(k not in row for k in ks):return 'absent',None
 if any(row[k] is None for k in ks):return 'null',None
 return 'complete',tuple(atom(row[k]) for k in ks)
def state(k,parents):
 if k[0]!='complete':return k[0]
 n=sum(p[0]=='complete' and p[1]==k[1] for p in parents)
 return 'orphan' if n==0 else 'valid' if n==1 else 'ambiguous'
def budget(n,b):return 'exceeded' if n>b else 'within_budget'
def independent(q,r):
 c=q['children'];rels=q['relationships'];masks=[[0,0,0] for _ in c];relation=[];need(r['supplied_child_rows']==len(c) and r['relationship_count']==len(rels))
 for i,(s,a) in enumerate(zip(rels,r['relations'])):
  ps=[key(p,s['parent_keys']) for p in s['parents']];cs=[key(p,s['child_keys']) for p in c]
  pc=collections.Counter((p[0] if p[0]!='complete' else 'duplicate' if sum(t[0]=='complete' and t[1]==p[1] for t in ps)>1 else 'unique') for p in ps)
  cc=collections.Counter();qc=collections.Counter()
  for j,k in enumerate(cs):
   raw=state(k,ps);cc[raw]+=1
   status='valid' if raw=='valid' else 'violated' if raw=='orphan' else 'withheld' if raw=='ambiguous' else s[raw+'_policy'];qc[status]+=1
   if status!='valid':masks[j][('violated','withheld','allowed').index(status)]|=1<<i
  z=dict(relationship_ordinal=i,stdout_sha256=s['stdout_sha256'],key_arity=len(s['parent_keys']),absent_policy=s['absent_policy'],null_policy=s['null_policy'],original_parent_counts=dict(input=len(ps),**{k:pc[k] for k in ('unique','duplicate','absent','null')}),original_child_counts=dict(input=len(c),**{k:cc[k] for k in ('valid','ambiguous','orphan','absent','null')}),actual_valid_rows=qc['valid'],violation_rows=qc['violated'],withheld_rows=qc['withheld'],allowed_nonapplicable_rows=qc['allowed'],max_violating_rows=s['max_violating_rows'],max_withheld_rows=s['max_withheld_rows'],violation_budget_status=budget(qc['violated'],s['max_violating_rows']),withheld_budget_status=budget(qc['withheld'],s['max_withheld_rows']))
  need(cj(z)==cj(a));relation.append(z)
 need(len(relation)==len(rels)==len(r['relations']))
 masks=[tuple(m) for m in masks];hist=collections.Counter(masks);need(cj(r['row_mask_counts'])==cj([dict(violation_mask=v,withheld_mask=w,allowed_mask=a,row_count=n) for (v,w,a),n in sorted(hist.items())]))
 pairwise=[]
 for i in range(len(rels)):
  for j in range(i+1,len(rels)):
   x,y=1<<i,1<<j
   pairwise.append(dict(left_ordinal=i,right_ordinal=j,both_violation_rows=sum(bool(v&x and v&y) for v,w,a in masks),both_withheld_rows=sum(bool(w&x and w&y) for v,w,a in masks),left_violation_right_withheld_rows=sum(bool(v&x and w&y) for v,w,a in masks),right_violation_left_withheld_rows=sum(bool(v&y and w&x) for v,w,a in masks)))
 need(cj(pairwise)==cj(r['pairwise']))
 av=sum(bool(v) for v,w,a in masks);aw=sum(bool(w) for v,w,a in masks);both=sum(bool(v and w) for v,w,a in masks)
 glob=dict(any_violation_rows=av,any_withheld_rows=aw,any_violation_and_withheld_rows=both,violation_only_rows=av-both,withheld_only_rows=aw-both,neither_violation_nor_withheld_rows=len(c)-av-aw+both,all_relationships_actual_valid_rows=hist[(0,0,0)])
 for k,v in glob.items():need(type(r[k]) is int and r[k]==v)
 jv,jw=q['max_any_violating_rows'],q['max_any_withheld_rows'];vb,wb=budget(av,jv),budget(aw,jw)
 need(r['max_any_violating_rows']==jv and r['max_any_withheld_rows']==jw and r['joint_violation_budget_status']==vb and r['joint_withheld_budget_status']==wb)
 ex=vb=='exceeded' or wb=='exceeded' or any(a['violation_budget_status']=='exceeded' or a['withheld_budget_status']=='exceeded' for a in relation)
 label='observed_budget_exceeded' if ex else 'withheld_within_budget' if aw else 'empty_supplied_rows' if not c else 'satisfied_on_supplied_budget'
 need(label==r['qualification'])
 return masks
def fraction(x):return dict(numerator=x.numerator,denominator=x.denominator)
def effect(a,b,c,d):
 # Cell order c0p0,c0p1,c1p0,c1p1. Both orders telescope.
 c0=c-a;c1=d-b;p0=b-a;p1=d-c
 need(c0+p1==p0+c1==d-a)
 cs=(Fraction(c0)+c1)/2;ps=(Fraction(p0)+p1)/2;need(cs+ps==d-a)
 return dict(cell_counts=[a,b,c,d],endpoint_net=d-a,child_change_fixed_parent0=c0,child_change_fixed_parent1=c1,parent_change_fixed_child0=p0,parent_change_fixed_child1=p1,interaction=d-b-c+a,symmetric_child_component=fraction(cs),symmetric_parent_component=fraction(ps))
def literal(q):
 return dict(max_any_violating_rows=q['max_any_violating_rows'],max_any_withheld_rows=q['max_any_withheld_rows'],relationships=[{k:z[k] for k in FIELDS} for z in q['relationships']])
def audit(v):
 exact(v,('cells','row_pairs'));exact(v['cells'],CELLS);s=[v['cells'][k] for k in CELLS]
 for x in s:
  exact(x,('request','stdout_sha256'));need(type(x['stdout_sha256']) is str and re.fullmatch('[0-9a-f]{64}',x['stdout_sha256']) is not None)
  exact(x['request'],('children','relationships','max_any_violating_rows','max_any_withheld_rows'))
 q=[x['request'] for x in s];n=len(q[0]['children']);need(type(q[0]['children']) is list and n<=256 and all(type(x['children']) is list and len(x['children'])==n for x in q))
 need(all(cj(literal(x))==cj(literal(q[0])) for x in q))
 need(cj(q[0]['children'])==cj(q[1]['children']) and cj(q[2]['children'])==cj(q[3]['children']))
 def parents(x):return [z['parents'] for z in x['relationships']]
 need(cj(parents(q[0]))==cj(parents(q[2])) and cj(parents(q[1]))==cj(parents(q[3])))
 pairs=v['row_pairs'];need(type(pairs)is list and len(pairs)==n and all(type(p)is list and len(p)==2 and all(type(i)is int and 0<=i<n for i in p) for p in pairs));need({p[0] for p in pairs}==set(range(n))=={p[1] for p in pairs})
 held=checked()
 with tempfile.TemporaryDirectory(prefix='l07-change-decomposition-') as d:
  root=Path(d)
  for rel,b in held:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  r=[actual(root,z) for z in s]
 masks=[independent(x,a) for x,a in zip(q,r)]
 joint=collections.Counter(tuple((masks[0][i],masks[1][i],masks[2][j],masks[3][j])) for i,j in pairs)
 need(sum(joint.values())==n)
 for ci in range(4):
  marginal=collections.Counter()
  for k,val in joint.items():marginal[k[ci]]+=val
  need(marginal==collections.Counter(masks[ci]))
 global_effect={k:effect(*(a[k] for a in r)) for k in GLOBAL}
 per_relation=[dict(relationship_ordinal=i,effects={k:effect(*(a['relations'][i][k] for a in r)) for k in LOCAL},
 ambiguity_effect=effect(*(a['relations'][i]['original_child_counts']['ambiguous'] for a in r))) for i in range(r[0]['relationship_count'])]
 per_pair=[dict(left_ordinal=p['left_ordinal'],right_ordinal=p['right_ordinal'],effects={k:effect(*(a['pairwise'][i][k] for a in r)) for k in PAIR}) for i,p in enumerate(r[0]['pairwise'])]
 return dict(schema='pocket.lattice.l07.parallel_reference_change_decomposition.v1',request_sha256=sha(cj(v)),cell_order=list(CELLS),cell_scope=['supplied_endpoint_0','cross_combination','cross_combination','supplied_endpoint_1'],cell_stdout_sha256=[x['stdout_sha256'] for x in s],cell_qualification=[a['qualification'] for a in r],supplied_pair_count=n,global_effects=global_effect,relation_effects=per_relation,pairwise_effects=per_pair,paired_cell_mask_counts=[dict(cell_masks=[list(z) for z in key],row_count=ct) for key,ct in sorted(joint.items())],scope='Descriptive integer count arithmetic on four supplied literal child/parent combinations and caller-declared row correspondence. Cross-combinations are not observed endpoints; no causal attribution, inferred identities, repair or authorization.',actual_identity_inferred=False,causal_effect_inferred=False,repair_selected=False,external_completeness_verified=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(4*LIMIT+16385);need(len(raw)<=4*LIMIT+16384);v=parse(raw);need(len(cj(v))<=4*LIMIT+16384);out=cj(audit(v))+b'\n';need(len(out)<=1048576);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,OSError,RecursionError,UnicodeError,subprocess.SubprocessError):print('{"error":"INVALID_REFERENCE_CHANGE_DECOMPOSITION"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
