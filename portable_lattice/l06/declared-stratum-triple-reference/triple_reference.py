"""Fixed actual E7 triple-common receipt and two exact weighted I comparisons."""
import hashlib,json,os,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
E='portable_lattice/l20/compositional-acceptance-v2/slice-e7/slice_e7.py'
I='portable_lattice/l06/paired-discordance/discordance.py'
PINS=(('portable_lattice/l12/attrition.py', 4857, '036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'), ('portable_lattice/l12/common-eligible-denominators/common_eligible.py', 9917, '3c3d2c1e8da8193a54ae66477c2f292a5cd97566e88021dd7fdb63fd7b92fed2'), ('portable_lattice/l12/coupled-retention/coupled_retention.py', 8367, '303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df'), ('portable_lattice/l12/cross-horizon-joint/cross_horizon.py', 9990, 'b369d3f7b513fb8916eaf11b30e801788838c9473a353dccf853f839b8db98cc'), ('portable_lattice/l12/roster-retention-bounds/retention_bounds.py', 6774, '9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48'), ('portable_lattice/l12/three-wave-common-support/three_common.py', 9652, 'f8abb39b6480ca656d51aeee40df6bfbbb9794fc488684af6cfa00bf7637d361'), ('portable_lattice/l06/missingness.py', 6459, 'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'), ('portable_lattice/l06/observed-frontier/observed_frontier.py', 8842, 'dcbe2e69008415d6f51a960e7ff0dad069be6f469476d25d0ecb1aad717a68ce'), ('portable_lattice/l06/paired-discordance/discordance.py', 8064, '82f7e2e076c336549fa837e6761a3c8484f06d538c9e813b9e1121985cbd1a6b'), ('portable_lattice/l06/paired-outcome-denominators/denominators.py', 9840, '24214f5ad3ade0d9e2bb47b94821972c8a998bc5e1c07af6722f44a6812c2497'), ('portable_lattice/l20/compositional-acceptance-v2/slice-e7/slice_e7.py', 11871, 'a1898ed0ddff1d4d0f67d25b9fcac5a56ad28b42432c7640dd56dd324e3fcc7e'))
MAX=3*1024*1024; LABELS=('left_outcome','right_outcome'); CELLS=('tt','tf','ft','ff')
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError()
def exact(x,k):need(type(x) is dict and set(x)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(ps):
 d={}
 for k,v in ps:need(k not in d);d[k]=v
 return d
def integer(s):need(s!='-0' and len(s)<=17);v=int(s);need(abs(v)<2**53);return v
def no(_):raise ValueError()
def parse(b):return json.loads(b.decode('utf8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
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
def run(root,entry,q,pin,cap,schema):
 need(entry in (E,I) and type(pin) is str and re.fullmatch('[0-9a-f]{64}',pin) is not None)
 raw=canon(q);need(len(raw)<=cap)
 r=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=180)
 need(r.returncode==0 and not r.stderr and len(r.stdout)<=1024*1024 and sha(r.stdout)==pin)
 v=parse(r.stdout);need(canon(v)+b'\n'==r.stdout and v['schema']==schema and v['request_sha256']==sha(raw));return v
def label(s):need(type(s) is str and bool(s.strip()) and len(s.encode('utf8'))<=128 and all(ord(c)>=32 and ord(c)!=127 for c in s));return s
def partition(raw,ids):
 need(type(raw) is list and 1<=len(raw)<=4);seen=set();labels=set();groups=[]
 for x in raw:
  exact(x,('stratum_id','roster_ids','weight'));s=label(x['stratum_id']);w=x['weight'];members=x['roster_ids'];need(s not in labels and type(w) is int and 0<=w<=1000000)
  need(type(members) is list and len(members)<=64)
  for n in members:need(type(n) is str and n in ids and n not in seen);seen.add(n)
  labels.add(s);groups.append((s,sorted(members),w))
 need(seen==ids and sum(w for _,_,w in groups)>0);return groups
def rate(n,d):return str(Fraction(n,d)) if d else None
def paired(c):
 n=sum(c.values());d=c['tf']+c['ft']
 return dict(cells={k:c[k] for k in CELLS},cell_rates={k:rate(c[k],n) for k in CELLS} if n else None,denominator=n,discordance_count=d,discordance_rate=rate(d,n),signed_difference=rate(c['ft']-c['tf'],n))
def expectation(groups,trip,k):
 projected=[];expected=[];pool=Counter();weighted=Counter();unavailable=[];total=sum(w for _,_,w in groups)
 for s,members,w in groups:
  v=[trip[n] for n in members if n in trip];n=len(v)
  rows=[dict(zip(LABELS,(t[k],t[k+1]))) for t in v]
  c=Counter(''.join('t' if b else 'f' for b in (t[k],t[k+1])) for t in v)
  projected.append(dict(stratum_id=s,minimum_complete=0,rows=rows));pool.update(c)
  expected.append(dict(stratum_id=s,weight=w,paired=paired(c),membership=dict(both=n,left_only=0,right_only=0,neither=0),outcome_states=[dict(absent=0,null=0,observed=n)]*2))
  if w:
   if not n:unavailable.append(s)
   else:
    for key in CELLS:weighted[key]+=Fraction(w*c[key],total*n)
 want=dict(required_columns=[],candidates=[dict(column=k,cost=0) for k in LABELS],strata=projected)
 if unavailable:r=dc=sd=None
 else:
  need(sum(weighted.values())==1);r={key:str(weighted[key]) for key in CELLS};dc=str(weighted['tf']+weighted['ft']);sd=str(weighted['ft']-weighted['tf'])
 ref=dict(total_weight=total,unavailable_positive_weight_strata=sorted(unavailable),cell_rates=r,discordance_rate=dc,signed_difference=sd)
 return want,sorted(expected,key=lambda x:x['stratum_id']),paired(pool),ref
def prepare(wrapped,want,groups):
 exact(wrapped,('request','stdout_sha256'));i=wrapped['request'];exact(i,('denominator_request','denominator_stdout_sha256','weights'))
 d=i['denominator_request'];exact(d,('frontier_request','frontier_stdout_sha256','analyses'))
 analyses=[dict(analysis_id=x,outcome_column=x+'_outcome',optional_columns=[x+'_outcome']) for x in ('left','right')]
 need(canon(d['frontier_request'])==canon(want) and canon(d['analyses'])==canon(analyses) and canon(i['weights'])==canon([dict(stratum_id=s,weight=w) for s,_,w in groups]))
 return i
def audit(q):
 exact(q,('e7_request','e7_stdout_sha256','strata','weighted_pairs'));need(len(canon(q))<=MAX)
 saved=pins()
 with tempfile.TemporaryDirectory(prefix='l06-triple-reference-') as t:
  root=Path(t)
  for rel,b in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  e=q['e7_request'];a=run(root,E,e,q['e7_stdout_sha256'],1536*1024+16384,'pocket.lattice.l20.three_wave_common_adjacent_pairs.v1')
  pj=e['panel_request'];c=pj['joint_request'];panel=c['coupled_request']['panel'];ids=set(panel['baseline_roster'])
  need(len(ids)==len(panel['baseline_roster'])==a['baseline_roster_count']<=64 and a['individual_rows_disclosed'] is False and a['actual_eligibility_inferred'] is False and a['actual_observation_inferred'] is False)
  groups=partition(q['strata'],ids);total=sum(w for _,_,w in groups)
  base=dict(schema='pocket.lattice.l06.declared_stratum_triple_reference.v1',request_sha256=sha(canon(q)),e7_stdout_sha256=q['e7_stdout_sha256'],classification=a['classification'],actual_families=a['actual_families'],roster_count=len(ids),unknown_selected_cells=a['unknown_selected_cells'],common_eligible_count=a['common_eligible_count'],stratum_count=len(groups),total_weight=total,individual_rows_disclosed=False,scope='Synthetic supplied fully reported triple-common cohort, caller declared disjoint strata and fixed nonnegative reference weights. No imputation, population, probability, causal inference, inferred identity or actual selection. Endpoint signed rate difference only, not endpoint discordance.')
  if a['classification']!='matched_known_triple_common_adjacent_pairs':
   need(a['classification'] in ('withheld_unknown_selected_cells','withheld_nonmatching_three_wave_model','withheld_original_conjunction','withheld_zero_triple_common') and a['actual_families']==['L12'] and a['adjacent_pairs'] is None and q['weighted_pairs'] is None)
   return dict(base,weighted_consumer_invoked=False,weighted_stdout_sha256=None,pooled_pairs=None,triple_mask_counts=None,weighted_wave_rates=None,weighted_adjacent_signed_differences=None,weighted_endpoint_signed_difference=None,weighted_references=None,positive_empty_strata_count=None)
  need(a['actual_families']==['L12','L06'] and a['unknown_selected_cells']==0 and a['original_conjunction_true'] is True)
  waves=panel['selected_waves'];need(len(waves)==3 and len(c['targets'])==3 and [c['targets'][k]['wave'] for k in pj['target_indices']]==waves and all(c['targets'][k]['mode']=='repeat' for k in pj['target_indices']))
  rec={(r['id'],r['wave']):r for r in panel['records'] if r['wave'] in waves};need(len(rec)==len(ids)*3)
  trip={}
  for n in sorted(ids):
   rr=[rec[n,w] for w in waves];need(all(type(x['eligible']) is bool and type(x['observed']) is bool and (x['eligible'] or not x['observed']) for x in rr))
   if all(x['eligible'] for x in rr):trip[n]=tuple(x['observed'] for x in rr)
  n=len(trip);need(n==a['common_eligible_count']>0 and [sum(v[k] for v in trip.values()) for k in range(3)]==a['common_observed_counts'])
  masks=[0]*8
  for v in trip.values():masks[sum(2**k for k in range(3) if v[k])]+=1
  need(sum(masks)==n)
  wrapped=q['weighted_pairs'];need(type(wrapped) is list and len(wrapped)==2)
  plans=[expectation(groups,trip,k) for k in (0,1)]
  # Validate both literal projections before either actual I call.
  requests=[prepare(wrapped[k],plans[k][0],groups) for k in (0,1)]
  pooled=[];references=[]
  for k,(want,strata,p,ref) in enumerate(plans):
   i=run(root,I,requests[k],wrapped[k]['stdout_sha256'],524288,'pocket.lattice.l06.paired_discordance.v1')
   need(i['strata']==strata and i['pooled']==p and i['reference']==ref and i['denominator_stdout_sha256']==requests[k]['denominator_stdout_sha256'] and i['frontier_stdout_sha256']==requests[k]['denominator_request']['frontier_stdout_sha256'])
   ep=a['adjacent_pairs'][k];need(all(canon(ep[key])==canon(val) for key,val in p.items()) and p['denominator']==n)
   pooled.append(p);references.append(dict(available=not ref['unavailable_positive_weight_strata'],total_weight=total,cell_rates=ref['cell_rates'],discordance_rate=ref['discordance_rate'],signed_difference=ref['signed_difference']))
  active=[(w,[trip[x] for x in members if x in trip]) for _,members,w in groups if w]
  empty=sum(not vs for _,vs in active)
  need(all(len(ref['unavailable_positive_weight_strata'])==empty for _,_,_,ref in plans))
  if empty:wr=diff=end=None
  else:
   r=[sum(Fraction(w*sum(v[k] for v in vs),total*len(vs)) for w,vs in active) for k in range(3)]
   diff=[str(r[k+1]-r[k]) for k in (0,1)];end=str(r[2]-r[0]);wr=list(map(str,r))
   need(diff==[x['signed_difference'] for x in references] and sum(map(Fraction,diff))==Fraction(end))
   # Independent weighted rate parity: each actual I cell-rate marginal.
   for k,x in enumerate(references):
    cr={key:Fraction(val) for key,val in x['cell_rates'].items()}
    need(cr['tt']+cr['tf']==r[k] and cr['tt']+cr['ft']==r[k+1])
  return dict(base,classification='matched_known_declared_strata_triple_common',weighted_consumer_invoked=True,weighted_stdout_sha256=[x['stdout_sha256'] for x in wrapped],pooled_pairs=pooled,triple_mask_counts=masks,weighted_wave_rates=wr,weighted_adjacent_signed_differences=diff,weighted_endpoint_signed_difference=end,weighted_references=references,positive_empty_strata_count=empty)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX+1);need(len(raw)<=MAX)
  out=canon(audit(parse(raw)))+b'\n';need(len(out)<=16384);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError,ZeroDivisionError):print('{"error":"INVALID_DECLARED_STRATUM_TRIPLE_REFERENCE"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
