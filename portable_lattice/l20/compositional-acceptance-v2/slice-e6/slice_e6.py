"""Fixed conditional full-eligibility equivalence, never actual unknown-state projection."""
import hashlib,itertools,json,os,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
PINS=(
 ("portable_lattice/l12/attrition.py",4857,"036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427"),
 ("portable_lattice/l12/roster-retention-bounds/retention_bounds.py",6774,"9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48"),
 ("portable_lattice/l12/coupled-retention/coupled_retention.py",8367,"303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df"),
 ("portable_lattice/l12/cross-horizon-joint/cross_horizon.py",9990,"b369d3f7b513fb8916eaf11b30e801788838c9473a353dccf853f839b8db98cc"),
 ("portable_lattice/l12/common-eligible-denominators/common_eligible.py",9917,"3c3d2c1e8da8193a54ae66477c2f292a5cd97566e88021dd7fdb63fd7b92fed2"),
 ("portable_lattice/l12/common-eligible-discordance/discordance.py",10196,"6e98ad8780b2565f5cbd3efdf4325301f485a2011a9551f76b56bb3cacb66fd5"),
 ("portable_lattice/l06/paired-outcome-denominators/denominators.py",9840,"24214f5ad3ade0d9e2bb47b94821972c8a998bc5e1c07af6722f44a6812c2497"),
 ("portable_lattice/l06/observed-frontier/observed_frontier.py",8842,"dcbe2e69008415d6f51a960e7ff0dad069be6f469476d25d0ecb1aad717a68ce"),
 ("portable_lattice/l06/missingness.py",6459,"ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7"),
 ("portable_lattice/l06/paired-discordance/discordance.py",8064,"82f7e2e076c336549fa837e6761a3c8484f06d538c9e813b9e1121985cbd1a6b"),
 ("portable_lattice/l06/paired-unknown-sensitivity/sensitivity.py",8134,"db54810adb96a579c08de87dcf15488b37b2bf37116b110436aeebc128263e1f"),
)
H=PINS[5][0];J=PINS[-1][0];MAX_INPUT=1024*1024+16384;MAX_OUTPUT=1024*1024
MODE='explicit_full_eligibility_conditional_boolean_sensitivity';LABELS=('left_outcome','right_outcome')
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError('INVALID_CONDITIONAL_EQUIVALENCE')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(x):return hashlib.sha256(x).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(s!='-0' and len(s)<=17);v=int(s);need(abs(v)<=(1<<53)-1);return v
def no(_):raise ValueError('INVALID_CONDITIONAL_EQUIVALENCE')
def pins():
 out=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if p.is_symlink():raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  out.append((rel,b))
 return out
def run(root,entry,q,pin):
 need(entry in (H,J) and type(pin) is str and re.fullmatch('[0-9a-f]{64}',pin) is not None)
 proc=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=canon(q),capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=150)
 need(proc.returncode==0 and not proc.stderr and len(proc.stdout)<=4*1024*1024+1 and sha(proc.stdout)==pin)
 r=json.loads(proc.stdout);need(proc.stdout==canon(r)+b'\n' and r['request_sha256']==sha(canon(q)));return r
def shape(q,h):
 g=q['common_request'];c=g['joint_request'];panel=c['coupled_request']['panel'];ids=sorted(panel['baseline_roster']);waves=panel['selected_waves'];n=len(ids);idx=g['target_indices'];targets=c['targets']
 known={(r['id'],r['wave']):r for r in panel['records'] if r['wave'] in waves};missing=sum((i,w) not in known for i in ids for w in waves)
 need(n==h['baseline_roster_count']<=64 and missing==h['unknown_cell_count']<=8 and len(known)+missing==n*len(waves) and idx==h['nominated_target_indices'])
 # Explicit two targets must exhaust the selected waves, require exact
 # full-roster counts, not merely a weak bound or implied eligibility.
 compatible=len(waves)==len(targets)==2 and sorted(idx)==[0,1] and {t['wave'] for t in targets}==set(waves) and all(t['mode']=='repeat' and t['measure']=='eligible_count' and t['op']=='==' and t['value']==str(n) for t in targets) and not c['coupled_request']['equality_groups']
 if not compatible:return 'withheld_nonmatching_conditional_model',None
 if any(not r['eligible'] for r in known.values()):return 'withheld_known_ineligible_selected_cell',None
 # Deliberate hypothetical mapping ONLY in this exact condition. U
 # stays absent, never filled as actual Boolean observation.
 rows=[];decl=[]
 for j,i in enumerate(ids):
  row={}
  for side,label,k in zip(('left','right'),LABELS,idx):
   w=targets[k]['wave'];v=known.get((i,w))
   if v is not None:row[label]=v['observed']
   else:decl.append(dict(stratum_id='conditional_panel',row_ordinal=j,side=side,kind='absent'))
  rows.append(row)
 need(len(decl)==missing)
 return None,(rows,decl)
def expected(rows):
 return dict(required_columns=[],candidates=[dict(column=k,cost=0) for k in LABELS],strata=[dict(stratum_id='conditional_panel',minimum_complete=0,rows=rows)])
def analyses():return [dict(analysis_id=x,outcome_column=x+'_outcome',optional_columns=[x+'_outcome']) for x in ('left','right')]
def rate(v,n):return str(Fraction(v,n)) if n else None
def gstats(o,n):return dict(observed=o,denominator=n,rate=rate(o,n))
def report(n,u,hist):
 need(sum(hist.values())==2**u)
 ds=[k[0] for k in hist];ss=[k[1] for k in hist]
 return dict(denominator=n,unresolved_cell_count=u,completion_count=2**u,
   discordance_rate_bounds=[rate(min(ds),n),rate(max(ds),n)] if n else None,
   signed_difference_bounds=[rate(min(ss),n),rate(max(ss),n)] if n else None,
   joint_support=[dict(discordant_count=d,signed_count_right_minus_left=s,discordance_rate=rate(d,n),signed_difference=rate(s,n),completion_count=v) for (d,s),v in sorted(hist.items())])
def verify(h,j,rows,decl):
 n=len(rows);u=len(decl);need(u<=8)
 need(h['independent_completion_count']==h['coupled_completion_count']==3**u and h['joint_satisfying_completion_count']==2**u and h['all_defined_nonsatisfying_completion_count']==3**u-2**u and h['undefined_completion_count']==0)
 # Independent Boolean oracle: compare richer 2x2 joint cell counts
 # before projecting to the joint discordance/signed-count histogram.
 unknown=[(i,k) for i,row in enumerate(rows) for k in LABELS if k not in row];need(len(unknown)==u)
 oracle=Counter()
 for bits in itertools.product((False,True),repeat=u):
  v=[row.copy() for row in rows]
  for (i,k),b in zip(unknown,bits):v[i][k]=b
  c=Counter((r[LABELS[0]],r[LABELS[1]]) for r in v)
  oracle[(c[True,True],c[True,False],c[False,True],c[False,False])]+=1
 got=Counter();allcount=0;truecount=0
 for p in h['profiles']:
  k=p['completion_count'];need(type(k) is int and k>0);allcount+=k;f=p['conjunction_satisfied']
  need(f is True or f is False)
  if not f:continue
  truecount+=k;z=p['paired'];c=z['cells'];oo,om,mo,mm=(c[x] for x in ('oo','om','mo','mm'))
  need(all(type(i) is int and i>=0 for i in (oo,om,mo,mm)) and oo+om+mo+mm==n and p['constraint_results']==[True,True] and p['common_eligible']==n and p['left_only_eligible']==p['right_only_eligible']==p['neither_eligible']==0)
  d=om+mo;s=mo-om;need(z==dict(denominator=n,cells=c,discordance_count=d,discordance_rate=rate(d,n),signed_difference=rate(s,n)) and p['common_rate_difference_right_minus_left']==p['own_rate_difference_right_minus_left']==rate(s,n))
  for a,o,ix in zip(p['analyses'],(oo+om,oo+mo),h['nominated_target_indices']):
   need(a['target_index']==ix and a['own']==a['common']==gstats(o,n) and a['exclusive']==gstats(0,0))
  got[(oo,om,mo,mm)]+=k
 need(allcount==3**u and truecount==2**u and got==oracle)
 hist=Counter();discord=Counter()
 for (oo,om,mo,mm),k in oracle.items():hist[om+mo,mo-om]+=k;discord[Fraction(om+mo,n) if n else None]+=k
 support=report(n,u,hist);rates=sorted((d,c) for d,c in discord.items() if d is not None)
 expected_h=dict(completion_count=2**u,defined_common_count=2**u if n else 0,undefined_common_count=0 if n else 2**u,rate_min=str(rates[0][0]) if rates else None,rate_max=str(rates[-1][0]) if rates else None,rate_support=[dict(rate=str(d),completion_count=c) for d,c in rates])
 need(h['support']['original_conjunction_satisfying']==expected_h)
 need(len(j['strata'])==1 and j['strata'][0]['stratum_id']=='conditional_panel' and j['strata'][0]['scenario']==j['pooled_scenario']==support and j['strata'][0]['context_excluded_rows']==0 and j['strata'][0]['unresolved_kind_counts']==dict(absent=u,null=0))
 # Observed ordinary common rows are validated separately, not equated
 # to a hypothetical conditional completion from L12.
 c=Counter((r[LABELS[0]],r[LABELS[1]]) for r in rows if all(k in r for k in LABELS))
 oc={k:c[v] for k,v in zip(('tt','tf','ft','ff'),((True,True),(True,False),(False,True),(False,False)))};m=sum(oc.values());d=oc['tf']+oc['ft'];s=oc['ft']-oc['tf']
 obs=dict(denominator=m,cells=oc,cell_rates={k:rate(v,m) for k,v in oc.items()} if m else None,discordance_count=d,discordance_rate=rate(d,m),signed_difference=rate(s,m))
 need(j['observed_pooled']==j['strata'][0]['observed_common']==obs)
 return support,m
def audit(q):
 need(type(q) is dict and set(q)=={'panel_request','panel_stdout_sha256','compatibility','sensitivity_request','sensitivity_stdout_sha256'} and len(canon(q))<=MAX_INPUT and q['compatibility']=={'mode':MODE})
 pq=q['panel_request'];need(type(pq) is dict and len(canon(pq))<=524288+2048)
 saved=pins()
 with tempfile.TemporaryDirectory(prefix='l20-e6-') as td:
  root=Path(td)
  for rel,b in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  h=run(root,H,pq,q['panel_stdout_sha256']);need(h['schema']=='pocket.lattice.l12.common_eligible_discordance.v1' and h['assignment_selected'] is False and h['actual_eligibility_inferred'] is False and h['actual_observation_inferred'] is False and h['individual_trajectories_disclosed'] is False)
  reason,proj=shape(pq,h)
  base=dict(schema='pocket.lattice.l20.conditional_full_eligibility_equivalence.v1',request_sha256=sha(canon(q)),panel_stdout_sha256=q['panel_stdout_sha256'],compatibility_mode=MODE,baseline_roster_count=h['baseline_roster_count'],unknown_selected_cells=h['unknown_cell_count'],nominated_target_indices=h['nominated_target_indices'],original_ternary_completion_count=h['independent_completion_count'],original_admissible_completion_count=h['coupled_completion_count'],original_conjunction_satisfying_count=h['joint_satisfying_completion_count'],scope='Only exact full eligibility conditional subset under supplied repeat model; unknown O/M Boolean possibilities are hypothetical, not actual eligibility or observation. No imputation, assignment, probability, population or dropout inference.',actual_eligibility_inferred=False,actual_observation_inferred=False,imputation_performed=False,assignment_selected=False,individual_rows_disclosed=False)
  if reason:
   need(q['sensitivity_request'] is None and q['sensitivity_stdout_sha256'] is None)
   return dict(base,classification=reason,actual_families=['L12'],conditional_boolean_completion_count=None,conditional_support=None,projection_sha256=None,sensitivity_stdout_sha256=None,observed_common_rows=None)
  rows,decl=proj;jq=q['sensitivity_request'];need(type(jq) is dict and set(jq)=={'discordance_request','discordance_stdout_sha256','unresolved_cells','mode'} and len(canon(jq))<=524288+8192 and jq['mode']=='explicit_unknown_boolean_context_sensitivity')
  ordinary=jq['discordance_request'];need(type(ordinary) is dict and set(ordinary)=={'denominator_request','denominator_stdout_sha256','weights'})
  den=ordinary['denominator_request'];need(type(den) is dict and set(den)=={'frontier_request','frontier_stdout_sha256','analyses'})
  want=expected(rows);need(canon(den['frontier_request'])==canon(want) and canon(den['analyses'])==canon(analyses()) and canon(ordinary['weights'])==canon([dict(stratum_id='conditional_panel',weight=1)]) and canon(jq['unresolved_cells'])==canon(decl))
  j=run(root,J,jq,q['sensitivity_stdout_sha256'])
  need(j['schema']=='pocket.lattice.l06.paired_unknown_sensitivity.v1' and j['discordance_stdout_sha256']==jq['discordance_stdout_sha256'] and j['analysis_ids']==['left','right'] and j['mode']==jq['mode'] and j['individual_rows_disclosed'] is False and j['imputation_performed'] is False and j['completion_selected'] is False and j['population_inference_verified'] is False)
  support,m=verify(h,j,rows,decl)
  return dict(base,classification='matched_full_eligibility_conditional_support',actual_families=['L12','L06'],conditional_boolean_completion_count=support['completion_count'],conditional_support=support,projection_sha256=sha(canon(dict(frontier_request=want,unresolved_cells=decl))),sensitivity_stdout_sha256=q['sensitivity_stdout_sha256'],observed_common_rows=m)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
  q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
  out=canon(audit(q))+b'\n';need(len(out)<=MAX_OUTPUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):print('{"error":"INVALID_CONDITIONAL_EQUIVALENCE"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
