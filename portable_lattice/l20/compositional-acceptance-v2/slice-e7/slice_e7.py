"""Fixed actual three-wave common cohort to two adjacent paired audits."""
import hashlib,json,os,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
PINS=(('portable_lattice/l12/attrition.py', 4857, '036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'), ('portable_lattice/l12/common-eligible-denominators/common_eligible.py', 9917, '3c3d2c1e8da8193a54ae66477c2f292a5cd97566e88021dd7fdb63fd7b92fed2'), ('portable_lattice/l12/coupled-retention/coupled_retention.py', 8367, '303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df'), ('portable_lattice/l12/cross-horizon-joint/cross_horizon.py', 9990, 'b369d3f7b513fb8916eaf11b30e801788838c9473a353dccf853f839b8db98cc'), ('portable_lattice/l12/roster-retention-bounds/retention_bounds.py', 6774, '9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48'), ('portable_lattice/l12/three-wave-common-support/three_common.py', 9652, 'f8abb39b6480ca656d51aeee40df6bfbbb9794fc488684af6cfa00bf7637d361'), ('portable_lattice/l06/missingness.py', 6459, 'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'), ('portable_lattice/l06/observed-frontier/observed_frontier.py', 8842, 'dcbe2e69008415d6f51a960e7ff0dad069be6f469476d25d0ecb1aad717a68ce'), ('portable_lattice/l06/paired-discordance/discordance.py', 8064, '82f7e2e076c336549fa837e6761a3c8484f06d538c9e813b9e1121985cbd1a6b'), ('portable_lattice/l06/paired-outcome-denominators/denominators.py', 9840, '24214f5ad3ade0d9e2bb47b94821972c8a998bc5e1c07af6722f44a6812c2497'))
J='portable_lattice/l12/three-wave-common-support/three_common.py'
I='portable_lattice/l06/paired-discordance/discordance.py'
MODE='fully_reported_three_wave_common_to_adjacent_pairs'
LABELS=('left_outcome','right_outcome');STRATUM='triple_common'
MAX_INPUT=1536*1024+16384;MAX_OUTPUT=1024*1024
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError('INVALID_THREE_WAVE_HANDOFF')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(x):return hashlib.sha256(x).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(s!='-0' and len(s)<=17);v=int(s);need(abs(v)<=(1<<53)-1);return v
def no(_):raise ValueError('INVALID_THREE_WAVE_HANDOFF')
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
def run(root,entry,q,digest):
 need(entry in (J,I) and type(digest) is str and re.fullmatch('[0-9a-f]{64}',digest) is not None)
 proc=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=canon(q),capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=150)
 need(proc.returncode==0 and not proc.stderr and len(proc.stdout)<=4*1024*1024+1 and sha(proc.stdout)==digest)
 v=json.loads(proc.stdout);need(proc.stdout==canon(v)+b'\n' and v['request_sha256']==sha(canon(q)));return v
def rate(n,d):return str(Fraction(n,d)) if d else None
def expected(rows):
 return dict(required_columns=[],candidates=[dict(column=k,cost=0) for k in LABELS],strata=[dict(stratum_id=STRATUM,minimum_complete=0,rows=rows)])
def analyses():return [dict(analysis_id=x,outcome_column=x+'_outcome',optional_columns=[x+'_outcome']) for x in ('left','right')]
def projection(q,j):
 c=q['joint_request'];panel=c['coupled_request']['panel'];ids=sorted(panel['baseline_roster']);waves=panel['selected_waves'];targets=c['targets'];idx=q['target_indices']
 known={(r['id'],r['wave']):r for r in panel['records'] if r['wave'] in waves}
 missing=sum((i,w) not in known for i in ids for w in waves)
 need(len(ids)==j['baseline_roster_count']<=64 and missing==j['unknown_cell_count'] and len(known)+missing==len(ids)*len(waves) and idx==j['nominated_target_indices'])
 # No projection from an incomplete or broadened model, even if a
 # hypothetical J profile has a unique positive common count.
 if missing:return 'withheld_unknown_selected_cells',None
 compatible=len(waves)==len(targets)==3 and [targets[k]['wave'] for k in idx]==waves and all(targets[k]['mode']=='repeat' for k in idx)
 if not compatible:return 'withheld_nonmatching_three_wave_model',None
 en=[{i for i in ids if known[i,w]['eligible']} for w in waves]
 ob=[{i for i in ids if known[i,w]['observed']} for w in waves];need(all(o<=e for o,e in zip(ob,en)))
 common=set.intersection(*en);n=len(common);obs=[len(o&common) for o in ob];pairs=[len(en[a]&en[b]) for a,b in [(0,1),(0,2),(1,2)]]
 mask=[0]*8
 for i in ids:mask[sum(2**k for k,e in enumerate(en) if i in e)]+=1
 need(sum(mask)==len(ids))
 profile=dict(eligible_mask_counts=mask,own_eligible_counts=[len(e) for e in en],pairwise_eligible_counts=pairs,common_eligible_count=n,common_observed_counts=obs,all_three_observed_count=len(set.intersection(*ob)&common),completion_count=1)
 need(j['independent_completion_count']==j['coupled_completion_count']==1)
 def support(v,k):
  a=rate(v,n) if k else None;return dict(distinct_defined_values=int(a is not None),minimum=a,maximum=a)
 def summary(k):
  return dict(completion_count=k,common_defined_completion_count=k if n else 0,common_undefined_completion_count=0 if n else k,profiles=[profile] if k else [],common_denominator_counts=[dict(denominator=n,completion_count=1)] if k else [],common_rate_support=[support(v,k) for v in obs],adjacent_common_rate_difference_support=[support(obs[z+1]-obs[z],k) for z in (0,1)],all_three_common_observed_rate_support=support(profile['all_three_observed_count'],k))
 flags=j['original_conjunction_counts'];need(set(flags)=={'true','false','undefined'} and sum(flags.values())==1 and all(type(v) is int and v in (0,1) for v in flags.values()))
 need(j['all_admissible']==summary(1) and j['original_conjunction_true']==summary(flags['true']))
 context=dict(common_eligible_count=n,pairwise_eligible_counts=pairs,own_eligible_counts=profile['own_eligible_counts'],common_observed_counts=obs,original_conjunction_true=bool(flags['true']))
 if not flags['true']:return 'withheld_original_conjunction',(context,None)
 if not n:return 'withheld_zero_triple_common',(context,None)
 rows=[[dict(left_outcome=i in ob[k],right_outcome=i in ob[k+1]) for i in sorted(common)] for k in (0,1)]
 return None,(context,rows)
def verify_i(root,wrapped,rows,obs,k,n):
 need(type(wrapped) is dict and set(wrapped)=={'request','stdout_sha256'})
 dr=wrapped['request'];need(type(dr) is dict and set(dr)=={'denominator_request','denominator_stdout_sha256','weights'} and len(canon(dr))<=524288)
 den=dr['denominator_request'];want=expected(rows)
 need(type(den) is dict and set(den)=={'frontier_request','frontier_stdout_sha256','analyses'} and canon(den['frontier_request'])==canon(want) and canon(den['analyses'])==canon(analyses()) and canon(dr['weights'])==canon([dict(stratum_id=STRATUM,weight=1)]))
 i=run(root,I,dr,wrapped['stdout_sha256'])
 need(i['schema']=='pocket.lattice.l06.paired_discordance.v1' and i['denominator_stdout_sha256']==dr['denominator_stdout_sha256'] and i['frontier_stdout_sha256']==den['frontier_stdout_sha256'] and i['analysis_ids']==['left','right'] and i['population_inference_verified'] is False and i['imputation_performed'] is False and i['actual_selection_performed'] is False and i['individual_rows_disclosed'] is False)
 count=Counter((r[LABELS[0]],r[LABELS[1]]) for r in rows);cells={a+b:count[x,y] for a,x in [('t',True),('f',False)] for b,y in [('t',True),('f',False)]}
 need(sum(cells.values())==n and cells['tt']+cells['tf']==obs[k] and cells['tt']+cells['ft']==obs[k+1])
 rates={a:rate(v,n) for a,v in cells.items()};dc=cells['tf']+cells['ft'];signed=rate(cells['ft']-cells['tf'],n)
 need(signed==rate(obs[k+1]-obs[k],n))
 paired=dict(cells=cells,cell_rates=rates,denominator=n,discordance_count=dc,discordance_rate=rate(dc,n),signed_difference=signed)
 need(i['strata']==[dict(stratum_id=STRATUM,weight=1,paired=paired,membership=dict(both=n,left_only=0,right_only=0,neither=0),outcome_states=[dict(absent=0,null=0,observed=n)]*2)] and i['pooled']==paired)
 need(i['reference']==dict(total_weight=1,unavailable_positive_weight_strata=[],cell_rates=rates,discordance_rate=rate(dc,n),signed_difference=signed))
 return dict(paired,projection_sha256=sha(canon(want)),ordinary_stdout_sha256=wrapped['stdout_sha256'])
def audit(q):
 need(type(q) is dict and set(q)=={'panel_request','panel_stdout_sha256','compatibility','ordinary_pairs'} and len(canon(q))<=MAX_INPUT and q['compatibility']=={'mode':MODE})
 pj=q['panel_request'];need(type(pj) is dict and len(canon(pj))<=524288+1024)
 saved=pins()
 with tempfile.TemporaryDirectory(prefix='l20-e7-') as t:
  root=Path(t)
  for rel,b in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  j=run(root,J,pj,q['panel_stdout_sha256'])
  need(j['schema']=='pocket.lattice.l12.three_wave_common_support.v1' and j['actual_eligibility_inferred'] is False and j['assignment_selected'] is False and j['population_inference_verified'] is False)
  why,result=projection(pj,j)
  base=dict(schema='pocket.lattice.l20.three_wave_common_adjacent_pairs.v1',request_sha256=sha(canon(q)),panel_stdout_sha256=q['panel_stdout_sha256'],compatibility_mode=MODE,baseline_roster_count=j['baseline_roster_count'],unknown_selected_cells=j['unknown_cell_count'],nominated_target_indices=j['nominated_target_indices'],original_conjunction_counts=j['original_conjunction_counts'],scope='Exact supplied fully reported triple-common eligible cohort and two adjacent Boolean pair audits; pairwise support is not triple support. No actual eligibility, identity inference, population, probability, dropout or imputation.',individual_rows_disclosed=False,actual_eligibility_inferred=False,actual_observation_inferred=False,assignment_selected=False)
  context,rows=result if result is not None else (dict(common_eligible_count=None,pairwise_eligible_counts=None,own_eligible_counts=None,common_observed_counts=None,original_conjunction_true=None),None)
  if why:
   need(q['ordinary_pairs'] is None)
   return dict(base,**context,classification=why,actual_families=['L12'],adjacent_pairs=None)
  need(type(q['ordinary_pairs']) is list and len(q['ordinary_pairs'])==2)
  # Both exact caller projection contracts before activating either.
  for req,rs in zip(q['ordinary_pairs'],rows):
   need(type(req) is dict and set(req)=={'request','stdout_sha256'})
   dr=req['request'];need(type(dr) is dict and set(dr)=={'denominator_request','denominator_stdout_sha256','weights'})
   den=dr['denominator_request'];need(type(den) is dict and canon(den.get('frontier_request'))==canon(expected(rs)) and canon(den.get('analyses'))==canon(analyses()) and canon(dr['weights'])==canon([dict(stratum_id=STRATUM,weight=1)]))
  pairs=[verify_i(root,q['ordinary_pairs'][k],rows[k],context['common_observed_counts'],k,context['common_eligible_count']) for k in (0,1)]
  return dict(base,**context,classification='matched_known_triple_common_adjacent_pairs',actual_families=['L12','L06'],adjacent_pairs=pairs)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
  q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
  out=canon(audit(q))+b'\n';need(len(out)<=MAX_OUTPUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):print('{"error":"INVALID_THREE_WAVE_HANDOFF"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
