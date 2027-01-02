"""Explicit tolerance profile consistency on fixed actual N."""
import hashlib,json,os,re,subprocess,sys,tempfile
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ('portable_lattice/l18/common-support-continuity-contract/continuity.py',15084,'e0fa8dc7601d1bd29ff3fee8a6cebc6a38cc0b8ec43dc159c0b82a34dde8dd10'),
 ('portable_lattice/l18/cross-context-named-support/cross_context.py',14072,'123fd7022df92fd8fdf93c65cd6ac41013b7a3a1c576514fc5023b65d7aac736'),
 ('portable_lattice/l18/named-window-partition/partition.py',11621,'e7519b112f674ac5b3d4a7d0441b737dd75908b895e8a8813746758e956b3459'),
 ('portable_lattice/l18/named-pair-support/named.py', 8234, 'ca88a545a8ea6966996c91d328a6ae14dc90875fdefef4da4de21a46706decb5'),
 ('portable_lattice/l18/paired-group-survival/paired_group_survival.py', 7399, '62377ee4b48fb201fa0b76c5056b8ce1ae7c9aeafdc588832c3839aa942fa9a1'),
 ('portable_lattice/l18/version-frontier-delta/version_frontier_delta.py', 11656, '29f65e0dd41bb24b90b3bbb640c37a6c62d90d807a901fcb1cd69a4853488df1'),
 ('portable_lattice/l18/dependence-frontier/group_frontier.py', 9554, '812e6965acbd8d3c5e13be35b93078dfc79f892c05a2c51983bc0bf26dab1e57'),
 ('portable_lattice/l18/frontier/frontier.py', 5828, '12459756e223d8971ee047c888820ee762b8168b49bf43a1d6e213b51668d6c0'),
 ('portable_lattice/l18/intervals/bounds_audit.py', 6536, '2d2b5c13d83fc82d2ff1873639a2c9ed9ee9f6c1decb132b9fb154911e3e1cf8'),
 ('portable_lattice/l18/reconcile.py', 5846, 'd8cf3106af25f4ac0679811b8f1dc6e27e1823c78f5030e81cb1f6d5439886c8'),
 ('portable_lattice/l18/named-query-coexistence/coexistence.py', 8006, '372e5bcf3b2f5f0da2e4365ab12d7c25c12590665eef7b1b69de06ed93f7999a'),
 ('portable_lattice/l18/named-interval-containment/containment.py', 9101, '5000dcee110f24203311259da060678b685a5ca4f23d26cd8d08b18ab8d08c07'),
)
N=PINS[0][0];MAX_N=2*(4*1024*1024+8192)+32768+4096;MAX_IN=MAX_N+32768;MAX_OUT=2*1024*1024;MAX_ATOMS=1043
class PinError(ValueError):pass
def check(ok):
 if not ok:raise ValueError('INVALID_POLICY_COMPARISON')
def keys(x,k):check(type(x) is dict and set(x)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(x):check(type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None);return x
def unique(pairs):
 d={}
 for k,v in pairs:check(k not in d);d[k]=v
 return d
def no(_):raise ValueError('INVALID_POLICY_COMPARISON')
def pins():
 buffers=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if p.is_symlink() or p.parent.is_symlink():raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  buffers.append((rel,b))
 return buffers
from collections import Counter
from itertools import combinations
CRITERIA=('minimum_common_supported_fraction','maximum_gap_component_width','maximum_gap_singletons','maximum_unavailable_fraction','maximum_unavailable_singletons')
STATUSES=('pass','fail','withheld','pass_available_only')
REGIONS=('geometry','available','supported','gap','unavailable')
def fraction(x,bounded=False):
 check(type(x)is str and re.fullmatch(r'(0|[1-9][0-9]{0,63})(?:/[1-9][0-9]{0,63})?',x) is not None)
 v=F(x);check(str(v)==x and (not bounded or v<=1));return v
def width_fraction(x):
 # Original signed decimal endpoints allow a width numerator one digit
 # wider than the 64-digit input policy. Keep a separate bounded parser.
 check(type(x)is str and re.fullmatch(r'(0|[1-9][0-9]{0,79})(?:/[1-9][0-9]{0,79})?',x) is not None)
 v=F(x);check(str(v)==x);return v
def integer(s):
 check(re.fullmatch(r'0|[1-9][0-9]{0,3}',s) is not None);v=int(s);check(v<=MAX_ATOMS);return v
def policy(p):
 keys(p,CRITERIA+('zero_width_mode',))
 for k in ('minimum_common_supported_fraction','maximum_unavailable_fraction'):fraction(p[k],True)
 fraction(p['maximum_gap_component_width'])
 check(all(type(p[k])is int and 0<=p[k]<=MAX_ATOMS for k in ('maximum_gap_singletons','maximum_unavailable_singletons')))
 check(p['zero_width_mode'] in ('point_only','withhold'))
def validate(q):
 keys(q,('comparison_request','comparison_stdout_sha256','required_masks','required_queries','profiles'));pin(q['comparison_stdout_sha256'])
 masks=q['required_masks'];queries=q['required_queries'];check(type(masks)is list and 1<=len(masks)<=16 and all(type(i)is int and 0<=i<16 for i in masks) and len(masks)==len(set(masks)))
 check(type(queries)is list and 1<=len(queries)<=9 and all(type(i)is int and 0<=i<8 or i=='all_nominated' for i in queries) and len(queries)==len(set(queries)))
 ps=q['profiles'];check(type(ps)is list and 2<=len(ps)<=4)
 for x in ps:keys(x,('policy','continuity_stdout_sha256'));policy(x['policy']);pin(x['continuity_stdout_sha256'])
 check(len({canon(x['policy']) for x in ps})==len(ps))
 return [{k:v for k,v in q.items() if k!='profiles'}|{'policy':x['policy']} for x in ps]
def actual(q,requests):
 held=pins();out=[]
 with tempfile.TemporaryDirectory(prefix='l18-reviewed-policy-') as td:
  root=Path(td)
  for rel,b in held:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  for x,rq in zip(q['profiles'],requests):
   raw=canon(rq);check(len(raw)<=MAX_N);r=subprocess.run([sys.executable,'-I','-B',str(root/N)],input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=450)
   check(r.returncode==0 and not r.stderr and len(r.stdout)<=MAX_OUT and sha(r.stdout)==x['continuity_stdout_sha256'])
   a=json.loads(r.stdout);check(canon(a)+b'\n'==r.stdout and a['schema']=='pocket.lattice.l18.common_support_continuity_contract.v1' and a['input_sha256']==sha(raw) and a['comparison_request_sha256']==sha(canon(q['comparison_request'])) and a['comparison_stdout_sha256']==q['comparison_stdout_sha256'])
   check(all(a[k] is False for k in ('actual_measurement_verified','actual_quality_verified','source_truth_verified','source_ranking_performed','coordinate_selected','group_equivalence_inferred')));out.append(a)
 return out
def geometry(x):
 keys(x,('coordinate_width','component_count','singleton_count','point_atom_count','open_span_atom_count'))
 # Producer widths may need up to 64 digits on a literal decimal axis.
 w=width_fraction(x['coordinate_width']);c=x['component_count'];s=x['singleton_count'];p=x['point_atom_count'];o=x['open_span_atom_count']
 check(all(type(v)is int and 0<=v<=MAX_ATOMS for v in (c,s,p,o)) and s<=c<=p+o and s<=p and c-s<=o)
 check((c==0)==(p+o==0) and (w==0)==(o==0))
 return w,c,s,p,o
def conserved(a,b,c):
 check(all(a[i]+b[i]==c[i] for i in (0,3,4)))
def grade(row,p):
 g,av,s,ga,u=[geometry(row[k]) for k in REGIONS];conserved(av,u,g);conserved(s,ga,av)
 maxgap=width_fraction(row['largest_gap_component_width']);check(0<=maxgap<=ga[0] and (maxgap==0)==(ga[0]==0))
 if ga[1]:check(maxgap*ga[1]>=ga[0])
 f=s[0]/av[0] if av[0] else None;uf=u[0]/g[0] if g[0] else None
 check(row['common_supported_fraction']==(None if f is None else str(f)) and row['unavailable_fraction']==(None if uf is None else str(uf)))
 def ratio(v,region,limit,minimum):
  if v is None:return 'point_only' if region[1] and p['zero_width_mode']=='point_only' else 'undefined'
  return 'pass' if (v>=fraction(limit,True) if minimum else v<=fraction(limit,True)) else 'fail'
 checks=dict(minimum_common_supported_fraction=ratio(f,av,p['minimum_common_supported_fraction'],True),maximum_gap_component_width='pass' if maxgap<=fraction(p['maximum_gap_component_width']) else 'fail',maximum_gap_singletons='pass' if ga[2]<=p['maximum_gap_singletons'] else 'fail',maximum_unavailable_fraction=ratio(uf,g,p['maximum_unavailable_fraction'],False),maximum_unavailable_singletons='pass' if u[2]<=p['maximum_unavailable_singletons'] else 'fail')
 status='fail' if 'fail' in checks.values() else 'withheld' if not av[1] or 'undefined' in checks.values() else 'pass_available_only' if u[1] else 'pass'
 check(row['checks']==checks and row['status']==status);return status,checks
def overall(states):
 return 'fail' if 'fail' in states else 'withheld' if 'withheld' in states else 'pass_available_only' if 'pass_available_only' in states else 'pass'
def relation(a,b):
 if a['zero_width_mode']!=b['zero_width_mode']:return 'incomparable_zero_width_mode'
 def order(p):return (fraction(p['minimum_common_supported_fraction']),-fraction(p['maximum_gap_component_width']),-p['maximum_gap_singletons'],-fraction(p['maximum_unavailable_fraction']),-p['maximum_unavailable_singletons'])
 x,y=order(a),order(b);check(x!=y)
 if all(u>=v for u,v in zip(x,y)):return 'left_implies_right'
 if all(u<=v for u,v in zip(x,y)):return 'right_implies_left'
 return 'incomparable_numeric'
def implication(strict,loose):
 # Same zero-width rule and geometry preserve unresolved/point-only
 # outcomes; strict positive pass class and withheld cannot degrade.
 if strict!='fail':check(loose==strict)
 if loose=='fail':check(strict=='fail')
def check_implication(strict,loose):
 if strict in ('point_only','undefined'):check(loose==strict)
 elif strict=='pass':check(loose=='pass')
 else:check(strict=='fail' and loose in ('pass','fail'))
def audit(q):
 requests=validate(q);reports=actual(q,requests);ps=[x['policy'] for x in q['profiles']]
 requirements=[(m,v) for m in q['required_masks'] for v in q['required_queries']];n=len(requirements);check(1<=n<=144)
 common=[];results=[];profiles=[]
 for i,(a,p) in enumerate(zip(reports,ps)):
  rows=a['requirements'];check(len(rows)==n)
  result=[]
  for j,(row,(m,v)) in enumerate(zip(rows,requirements)):
   check(row['mask']==m and row['query']==v)
   evidence={k:row[k] for k in REGIONS+('largest_gap_component_width','common_supported_fraction','unavailable_fraction')}
   if i==0:common.append(evidence)
   else:check(canon(evidence)==canon(common[j]))
   result.append(grade(row,p))
  states=[x[0] for x in result];summary=overall(states);check(summary==a['contract_status']);results.append(result)
  profiles.append(dict(profile_ordinal=i,continuity_stdout_sha256=q['profiles'][i]['continuity_stdout_sha256'],contract_status=summary,requirement_status_counts={s:states.count(s) for s in STATUSES}))
 requirements_out=[]
 for j,(mask,query) in enumerate(requirements):
  requirements_out.append(dict(mask=mask,query=query,statuses=[rows[j][0] for rows in results],checks=[rows[j][1] for rows in results]))
 comparisons=[]
 for i,j in combinations(range(len(ps)),2):
  rel=relation(ps[i],ps[j]);comparable=rel in ('left_implies_right','right_implies_left')
  if comparable:
   strict,loose=(i,j) if rel=='left_implies_right' else (j,i)
   implication(profiles[strict]['contract_status'],profiles[loose]['contract_status'])
   for (ss,sc),(ls,lc) in zip(results[strict],results[loose]):
    implication(ss,ls)
    for k in CRITERIA:check_implication(sc[k],lc[k])
  transitions=Counter((a[0],b[0]) for a,b in zip(results[i],results[j]))
  check(sum(transitions.values())==n)
  clauses={}
  for k in CRITERIA:
   ct=Counter((a[1][k],b[1][k]) for a,b in zip(results[i],results[j]));check(sum(ct.values())==n)
   clauses[k]=[dict(left_state=x,right_state=y,count=v) for (x,y),v in sorted(ct.items())]
  comparisons.append(dict(left_profile=i,right_profile=j,relation=rel,implication_verified=True if comparable else None,requirement_status_transitions=[dict(left_state=x,right_state=y,count=v) for (x,y),v in sorted(transitions.items())],criterion_transitions=clauses))
 return dict(schema='pocket.lattice.l18.explicit_continuity_policy_comparison.v1',input_sha256=sha(canon(q)),comparison_request_sha256=sha(canon(q['comparison_request'])),comparison_stdout_sha256=q['comparison_stdout_sha256'],same_geometry_verified=True,requirements=requirements_out,profiles=profiles,comparisons=comparisons,scope='Exact comparison of only caller-provided policies against the same declared mathematical geometry. Numeric implication is not source quality or policy ranking; incomparable modes and tolerances are not selected or recommended.',actual_measurement_verified=False,actual_quality_verified=False,source_truth_verified=False,source_ranking_performed=False,coordinate_selected=False,group_equivalence_inferred=False,policy_selected=False,policy_generated=False,repair_performed=False)
def main():
 try:
  check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_IN+1);check(len(raw)<=MAX_IN)
  q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no);check(len(canon(q))<=MAX_IN)
  out=canon(audit(q))+b'\n';check(len(out)<=MAX_OUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,UnicodeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_POLICY_COMPARISON"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
