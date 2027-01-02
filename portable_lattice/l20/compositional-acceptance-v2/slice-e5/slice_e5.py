"""Fixed known-repeat-panel observation pairing handoff, no unknown projection."""
import hashlib,json,os,re,subprocess,sys,tempfile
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
)
H=PINS[5][0];I=PINS[-1][0]
MODE='fully_reported_repeat_panel_to_paired_discordance'
LABELS=('left_outcome','right_outcome')
MAX_INPUT=1024*1024+4096;MAX_OUTPUT=1024*1024
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError('INVALID_PAIRED_HANDOFF')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(x):return hashlib.sha256(x).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(s!='-0' and len(s)<=17);x=int(s);need(abs(x)<=(1<<53)-1);return x
def no(_):raise ValueError('INVALID_PAIRED_HANDOFF')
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
 need(entry in (H,I) and type(pin) is str and re.fullmatch('[0-9a-f]{64}',pin) is not None)
 proc=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=canon(q),capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=120)
 need(proc.returncode==0 and not proc.stderr and len(proc.stdout)<=4*1024*1024+1 and sha(proc.stdout)==pin)
 r=json.loads(proc.stdout);need(proc.stdout==canon(r)+b'\n' and r['request_sha256']==sha(canon(q)));return r
def projection(q,h):
 g=q['common_request'];c=g['joint_request'];p=c['coupled_request']['panel']
 ids=sorted(p['baseline_roster']);waves=p['selected_waves'];idx=g['target_indices']
 targets=[c['targets'][j] for j in idx]
 need(len(targets)==2 and all(t['mode']=='repeat' for t in targets) and targets[0]['wave']!=targets[1]['wave'])
 need(len(ids)==h['baseline_roster_count']<=64 and len(waves)<=8 and idx==h['nominated_target_indices'])
 known={(r['id'],r['wave']):r for r in p['records'] if r['wave'] in waves}
 missing=sum((i,w) not in known for i in ids for w in waves)
 need(missing==h['unknown_cell_count'] and len(known)+missing==len(ids)*len(waves))
 if missing:return missing,None
 rows=[];sets=[]
 for t in targets:
  w=t['wave'];e={i for i in ids if known[i,w]['eligible']};o={i for i in ids if known[i,w]['observed']};need(o<=e);sets.append((o,e))
 for i in ids:
  row={}
  for label,(o,e) in zip(LABELS,sets):
   if i in e:row[label]=i in o
  rows.append(row)
 # Original C constraints may be on additional targets or modes; preserve
 # H conjunction, never reinterpret it as common support qualification.
 return 0,(rows,sets)
def expected(rows):
 return dict(required_columns=[],candidates=[dict(column=k,cost=0) for k in LABELS],strata=[dict(stratum_id='known_panel',minimum_complete=0,rows=rows)])
def analyses():
 return [dict(analysis_id=x,outcome_column=x+'_outcome',optional_columns=[x+'_outcome']) for x in ('left','right')]
def rate(n,d):return str(Fraction(n,d)) if d else None
def stats(o,e):return dict(observed=len(o),denominator=len(e),rate=rate(len(o),len(e)))
def verify(h,i,projected,idx):
 rows,sets=projected;(o,x),(p,y)=sets;common=x&y
 need(h['independent_completion_count']==h['coupled_completion_count']==1 and len(h['profiles'])==1 and len(i['strata'])==1)
 hp=h['profiles'][0];st=i['strata'][0];need(hp['completion_count']==1 and st['stratum_id']=='known_panel' and st['weight']==1)
 membership=dict(both=len(common),left_only=len(x-y),right_only=len(y-x),neither=len(rows)-len(x|y))
 need(st['membership']==membership==dict(both=hp['common_eligible'],left_only=hp['left_only_eligible'],right_only=hp['right_only_eligible'],neither=hp['neither_eligible']))
 need(len(hp['analyses'])==2)
 for k,((observed,eligible),an) in enumerate(zip(sets,hp['analyses'])):
  need(an['target_index']==idx[k] and an['own']==stats(observed,eligible) and an['common']==stats(observed&common,common) and an['exclusive']==stats(observed-common,eligible-common))
  need(st['outcome_states'][k]==dict(absent=len(rows)-len(eligible),null=0,observed=len(eligible)))
 # Direct independent Boolean pair classification from the exact projected
 # data, plus independent roster-set intersection parity.
 count=Counter((a[LABELS[0]],a[LABELS[1]]) for a in rows if all(k in a for k in LABELS))
 cells=dict(oo=count[True,True],om=count[True,False],mo=count[False,True],mm=count[False,False])
 need(cells==dict(oo=len(o&p&common),om=len((o-p)&common),mo=len((p-o)&common),mm=len(common-(o|p))))
 n=len(common);dc=cells['om']+cells['mo'];signed=rate(cells['mo']-cells['om'],n)
 paired=dict(denominator=n,cells=cells,discordance_count=dc,discordance_rate=rate(dc,n),signed_difference=signed)
 need(sum(cells.values())==n and hp['paired']==paired and hp['common_rate_difference_right_minus_left']==signed)
 map_i=dict(tt='oo',tf='om',ft='mo',ff='mm');ic={k:cells[v] for k,v in map_i.items()};ir={k:rate(v,n) for k,v in ic.items()} if n else None
 ip=dict(denominator=n,cells=ic,cell_rates=ir,discordance_count=dc,discordance_rate=rate(dc,n),signed_difference=signed)
 need(st['paired']==i['pooled']==ip)
 r=i['reference'];need(r==dict(total_weight=1,unavailable_positive_weight_strata=[] if n else ['known_panel'],cell_rates=ir,discordance_rate=rate(dc,n),signed_difference=signed))
 flag=hp['conjunction_satisfied']
 need((h['joint_satisfying_completion_count'],h['all_defined_nonsatisfying_completion_count'],h['undefined_completion_count'])==(int(flag is True),int(flag is False),int(flag is None)))
 def support(k):
  defined=int(bool(n) and bool(k));rr=rate(dc,n) if defined else None
  return dict(completion_count=k,defined_common_count=defined,undefined_common_count=k-defined,rate_min=rr,rate_max=rr,rate_support=[dict(rate=rr,completion_count=1)] if defined else [])
 need(h['support']==dict(all_admissible=support(1),original_conjunction_satisfying=support(int(flag is True))))
 return paired,membership,flag
def audit(q):
 need(type(q) is dict and set(q)=={'panel_request','panel_stdout_sha256','compatibility','ordinary_request','ordinary_stdout_sha256'} and len(canon(q))<=MAX_INPUT and q['compatibility']=={'mode':MODE})
 pq=q['panel_request'];need(type(pq) is dict and len(canon(pq))<=524288+2048)
 saved=pins()
 with tempfile.TemporaryDirectory(prefix='l20-e5-') as td:
  root=Path(td)
  for rel,b in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  h=run(root,H,pq,q['panel_stdout_sha256'])
  need(h['schema']=='pocket.lattice.l12.common_eligible_discordance.v1' and h['assignment_selected'] is False and h['actual_eligibility_inferred'] is False and h['actual_observation_inferred'] is False and h['individual_trajectories_disclosed'] is False)
  missing,projected=projection(pq,h)
  base=dict(schema='pocket.lattice.l20.known_panel_paired_discordance.v1',request_sha256=sha(canon(q)),panel_stdout_sha256=q['panel_stdout_sha256'],compatibility_mode=MODE,baseline_roster_count=h['baseline_roster_count'],unknown_selected_cells=missing,nominated_target_indices=h['nominated_target_indices'],scope='Exact supplied fully reported repeat panel to anonymous paired Boolean discordance only; no actual eligibility, identity inference, population, probability, dropout or imputation.',individual_rows_disclosed=False,actual_eligibility_inferred=False,actual_observation_inferred=False,assignment_selected=False)
  if missing:
   need(q['ordinary_request'] is None and q['ordinary_stdout_sha256'] is None)
   return dict(base,classification='withheld_unknown_selected_cells',actual_families=['L12'],paired=None,membership=None,original_conjunction_satisfied=None,projection_sha256=None,ordinary_stdout_sha256=None)
  rows,_=projected;dr=q['ordinary_request'];need(type(dr) is dict and set(dr)=={'denominator_request','denominator_stdout_sha256','weights'} and len(canon(dr))<=524288)
  # Canonical equality differentiates false/absent/null and full ordinal order.
  want=expected(rows);den=dr['denominator_request'];need(type(den) is dict and set(den)=={'frontier_request','frontier_stdout_sha256','analyses'} and canon(den['frontier_request'])==canon(want) and canon(den['analyses'])==canon(analyses()) and canon(dr['weights'])==canon([dict(stratum_id='known_panel',weight=1)]))
  i=run(root,I,dr,q['ordinary_stdout_sha256'])
  need(i['schema']=='pocket.lattice.l06.paired_discordance.v1' and i['denominator_stdout_sha256']==dr['denominator_stdout_sha256'] and i['frontier_stdout_sha256']==den['frontier_stdout_sha256'] and i['analysis_ids']==['left','right'] and i['population_inference_verified'] is False and i['imputation_performed'] is False and i['actual_selection_performed'] is False and i['individual_rows_disclosed'] is False)
  paired,membership,flag=verify(h,i,projected,h['nominated_target_indices'])
  return dict(base,classification='matched_known_panel_paired_discordance',actual_families=['L12','L06'],paired=paired,membership=membership,original_conjunction_satisfied=flag,projection_sha256=sha(canon(want)),ordinary_stdout_sha256=q['ordinary_stdout_sha256'])
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
  q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
  out=canon(audit(q))+b'\n';need(len(out)<=MAX_OUTPUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):print('{"error":"INVALID_PAIRED_HANDOFF"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
