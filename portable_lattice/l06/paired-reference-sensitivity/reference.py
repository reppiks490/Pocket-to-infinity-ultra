"""Exact fixed caller-weight reference sensitivity over actual J paired support."""
import hashlib,json,math,os,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
('portable_lattice/l06/paired-outcome-denominators/denominators.py',9840,'24214f5ad3ade0d9e2bb47b94821972c8a998bc5e1c07af6722f44a6812c2497'),
('portable_lattice/l06/observed-frontier/observed_frontier.py',8842,'dcbe2e69008415d6f51a960e7ff0dad069be6f469476d25d0ecb1aad717a68ce'),
('portable_lattice/l06/missingness.py',6459,'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'),
('portable_lattice/l06/paired-discordance/discordance.py',8064,'82f7e2e076c336549fa837e6761a3c8484f06d538c9e813b9e1121985cbd1a6b'),
('portable_lattice/l06/paired-unknown-sensitivity/sensitivity.py',8134,'db54810adb96a579c08de87dcf15488b37b2bf37116b110436aeebc128263e1f'))
MAX_INPUT=524288+10240;MAX_OUT=1048576;MAX_COMPLETIONS=4096
CELLS=('tt','tf','ft','ff')
def need(x):
 if not x:raise ValueError()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=17);v=int(s);need(abs(v)<2**53);return v
def real(s):v=float(s);need(math.isfinite(v));return v
def no(_):raise ValueError()
def parse(b):return json.loads(b.decode('utf8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no)
def count(x,cap=4096):need(type(x) is int and 0<=x<=cap);return x
def pins():
 out=[]
 for r,n,h in PINS:
  p=ROOT/r;need(not p.is_symlink())
  with p.open('rb') as f:b=f.read(n+1)
  need(len(b)==n and sha(b)==h);out.append((r,b))
 return out
def actual(q,pin):
 need(type(pin) is str and re.fullmatch('[0-9a-f]{64}',pin) is not None)
 raw=canon(q);need(len(raw)<=524288+8192);saved=pins()
 with tempfile.TemporaryDirectory(prefix='l06-reference-') as t:
  root=Path(t)
  for r,b in saved:
   p=root/r;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  p=subprocess.run([sys.executable,'-I','-B',str(root/PINS[-1][0])],input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=120)
 need(p.returncode==0 and not p.stderr and len(p.stdout)<=MAX_OUT and sha(p.stdout)==pin)
 o=parse(p.stdout);need(canon(o)+b'\n'==p.stdout and o['schema']=='pocket.lattice.l06.paired_unknown_sensitivity.v1' and o['request_sha256']==sha(raw));return o
def rate(n,d):return str(Fraction(n,d)) if d else None
def pair_measure(c):
 n=sum(c.values());return dict(denominator=n,cells={k:c[k] for k in CELLS},cell_rates={k:rate(c[k],n) for k in CELLS} if n else None,discordance_count=c['tf']+c['ft'],discordance_rate=rate(c['tf']+c['ft'],n),signed_difference=rate(c['ft']-c['tf'],n))
def support(o):
 n=count(o['denominator'],256);u=count(o['unresolved_cell_count'],12);total=count(o['completion_count'])
 need(total==2**u and type(o['joint_support']) is list and 1<=len(o['joint_support'])<=total)
 h=Counter()
 for r in o['joint_support']:
  d=count(r['discordant_count'],n);s=r['signed_count_right_minus_left'];k=count(r['completion_count'])
  need(type(s) is int and -d<=s<=d and (d-s)%2==0 and k>0 and (d,s) not in h)
  need(r['discordance_rate']==rate(d,n) and r['signed_difference']==rate(s,n));h[d,s]=k
 need(sum(h.values())==total)
 ds,ss=zip(*h);need(o['discordance_rate_bounds']==([rate(min(ds),n),rate(max(ds),n)] if n else None) and o['signed_difference_bounds']==([rate(min(ss),n),rate(max(ss),n)] if n else None))
 return n,u,h
def combine(a,b):
 need(len(a)*len(b)<=MAX_COMPLETIONS)
 out=Counter()
 for (d,s),n in a.items():
  for (e,t),m in b.items():out[d+e,s+t]+=n*m
 need(sum(out.values())==sum(a.values())*sum(b.values())<=MAX_COMPLETIONS);return out
def audit(q):
 need(type(q) is dict and set(q)=={'sensitivity_request','sensitivity_stdout_sha256'} and len(canon(q))<=MAX_INPUT)
 j=q['sensitivity_request'];a=actual(j,q['sensitivity_stdout_sha256']);i=j['discordance_request']
 f=i['denominator_request']['frontier_request'];analysis=i['denominator_request']['analyses']
 weights={r['stratum_id']:count(r['weight'],1000000) for r in i['weights']}
 need(len(weights)==len(i['weights']) and 1<=len(weights)<=4)
 totalw=sum(weights.values());need(totalw>0)
 strata={r['stratum_id']:r['rows'] for r in f['strata']};need(set(strata)==set(weights)=={x['stratum_id'] for x in a['strata']} and len(strata)==len(a['strata']))
 context=set(f['required_columns']+analysis[0]['optional_columns']+analysis[1]['optional_columns'])-{x['outcome_column'] for x in analysis}
 pooled=Counter({(0,0):1});weighted=Counter({(Fraction(0),Fraction(0)):1});obs_pool=Counter();obs_weight=Counter();unavailable_obs=[];unavailable_hyp=0;totaln=totalu=0
 for r in a['strata']:
  sid=r['stratum_id'];w=weights[sid];rows=strata[sid];n,u,h=support(r['scenario'])
  ctx=[x for x in rows if all(k in x and x[k] is not None for k in context)]
  need(n==len(ctx) and count(r['context_excluded_rows'],256)+n==len(rows))
  cols=[x['outcome_column'] for x in analysis];known=Counter();kinds=Counter()
  for x in ctx:
   if all(k in x and x[k] is not None for k in cols):
    need(all(type(x[k]) is bool for k in cols));known[''.join('t' if x[k] else 'f' for k in cols)]+=1
   for k in cols:
    if k not in x:kinds['absent']+=1
    elif x[k] is None:kinds['null']+=1
  need(r['unresolved_kind_counts']=={k:kinds[k] for k in ('absent','null')} and sum(kinds.values())==u)
  need(pair_measure(known)==r['observed_common']);obs_pool.update(known);obsn=sum(known.values())
  if w:
   if not obsn:unavailable_obs.append(sid)
   else:
    for k in CELLS:obs_weight[k]+=Fraction(w*known[k],totalw*obsn)
   if not n:unavailable_hyp+=1
  totaln+=n;totalu+=u;need(totaln<=256 and totalu<=12)
  pooled=combine(pooled,h)
  local=Counter()
  for (d,s),m in h.items():
   key=(Fraction(w*d,totalw*n),Fraction(w*s,totalw*n)) if w and n else (Fraction(0),Fraction(0))
   local[key]+=m
  weighted=combine(weighted,local)
 pn,pu,ph=support(a['pooled_scenario']);need((pn,pu,ph)==(totaln,totalu,pooled) and totalu==len(j['unresolved_cells']) and pair_measure(obs_pool)==a['observed_pooled'])
 obs=a['observed_fixed_reference'];need(obs['total_weight']==totalw and sorted(obs['unavailable_positive_weight_strata'])==sorted(unavailable_obs))
 if unavailable_obs:
  need(obs['cell_rates'] is None and obs['discordance_rate'] is None and obs['signed_difference'] is None)
 else:
  need(sum(obs_weight.values())==1 and obs['cell_rates']=={k:str(obs_weight[k]) for k in CELLS} and obs['discordance_rate']==str(obs_weight['tf']+obs_weight['ft']) and obs['signed_difference']==str(obs_weight['ft']-obs_weight['tf']))
 observed=dict(available=not unavailable_obs,unavailable_positive_weight_strata_count=len(unavailable_obs),total_weight=totalw,cell_rates=obs['cell_rates'],discordance_rate=obs['discordance_rate'],signed_difference=obs['signed_difference'])
 hist=None;db=sb=None;total=sum(weighted.values());need(total==2**totalu)
 if not unavailable_hyp:
  need(all(0<=d<=1 and -d<=s<=d for d,s in weighted))
  hist=[dict(discordance_rate=str(d),signed_difference=str(s),completion_count=m) for (d,s),m in sorted(weighted.items())]
  ds,ss=zip(*weighted);db=[str(min(ds)),str(max(ds))];sb=[str(min(ss)),str(max(ss))]
 hypothetical=dict(available=unavailable_hyp==0,unavailable_positive_weight_strata_count=unavailable_hyp,total_weight=totalw,completion_count=total,joint_support=hist,discordance_rate_bounds=db,signed_difference_bounds=sb)
 return dict(schema='pocket.lattice.l06.paired_reference_sensitivity.v1',request_sha256=sha(canon(q)),sensitivity_stdout_sha256=q['sensitivity_stdout_sha256'],scope='Observed fixed reference and exact hypothetical joint support are separate; completion counts are multiplicities, not probabilities or population estimates. No inferred outcome or selected completion.',observed_reference=observed,hypothetical_reference=hypothetical,pooled_scenario=a['pooled_scenario'],individual_rows_disclosed=False,imputation_performed=False,completion_selected=False,population_inference_verified=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
  out=canon(audit(parse(raw)))+b'\n';need(len(out)<=MAX_OUT);sys.stdout.buffer.write(out);return 0
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError,ZeroDivisionError):
  print('{"error":"INVALID_PAIRED_REFERENCE_SENSITIVITY"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
