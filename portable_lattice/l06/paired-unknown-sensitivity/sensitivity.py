"""Exact sensitivity of explicit unknown Boolean outcomes in fixed complete context."""
import hashlib,itertools,json,math,os,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ("portable_lattice/l06/paired-outcome-denominators/denominators.py",9840,"24214f5ad3ade0d9e2bb47b94821972c8a998bc5e1c07af6722f44a6812c2497"),
 ("portable_lattice/l06/observed-frontier/observed_frontier.py",8842,"dcbe2e69008415d6f51a960e7ff0dad069be6f469476d25d0ecb1aad717a68ce"),
 ("portable_lattice/l06/missingness.py",6459,"ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7"),
 ("portable_lattice/l06/paired-discordance/discordance.py",8064,"82f7e2e076c336549fa837e6761a3c8484f06d538c9e813b9e1121985cbd1a6b"),
)
ENTRY=PINS[-1][0];MAX_INPUT=524288+8192;MAX_OUT=1048576;MAX_U=12
MODE='explicit_unknown_boolean_context_sensitivity'
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError('INVALID_PAIRED_SENSITIVITY')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(x):return hashlib.sha256(x).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=17);v=int(s);need(abs(v)<=(1<<53)-1);return v
def real(s):v=float(s);need(math.isfinite(v));return v
def no(_):raise ValueError('INVALID_PAIRED_SENSITIVITY')
def pinned():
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
def actual(q,pin):
 need(type(pin) is str and re.fullmatch('[0-9a-f]{64}',pin) is not None)
 saved=pinned()
 with tempfile.TemporaryDirectory(prefix='l06-paired-sensitivity-') as td:
  root=Path(td)
  for rel,b in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  r=subprocess.run([sys.executable,'-I','-B',str(root/ENTRY)],input=canon(q),capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=90)
 need(r.returncode==0 and not r.stderr and len(r.stdout)<=MAX_OUT and sha(r.stdout)==pin)
 v=json.loads(r.stdout);need(r.stdout==canon(v)+b'\n' and v['schema']=='pocket.lattice.l06.paired_discordance.v1' and v['request_sha256']==sha(canon(q)))
 return v
def observed(row,k):return k in row and row[k] is not None
def status(row,k):return 'absent' if k not in row else 'null' if row[k] is None else 'observed'
def rate(n,d):return str(Fraction(n,d)) if d else None
def pair_measure(c):
 n=sum(c.values());d=c['tf']+c['ft'];return dict(denominator=n,cells={k:c[k] for k in ('tt','tf','ft','ff')},cell_rates={k:rate(c[k],n) for k in ('tt','tf','ft','ff')} if n else None,discordance_count=d,discordance_rate=rate(d,n),signed_difference=rate(c['ft']-c['tf'],n))
def convolve(a,b):
 out=Counter()
 for (d,s),n in a.items():
  for (e,t),m in b.items():out[d+e,s+t]+=n*m
 return out
def support(n,h,u):
 need(sum(h.values())==2**u and all(0<=d<=n and -d<=s<=d and (d-s)%2==0 for d,s in h))
 ds=[d for d,s in h];ss=[s for d,s in h]
 return dict(denominator=n,unresolved_cell_count=u,completion_count=sum(h.values()),discordance_rate_bounds=[rate(min(ds),n),rate(max(ds),n)] if n else None,signed_difference_bounds=[rate(min(ss),n),rate(max(ss),n)] if n else None,
   joint_support=[dict(discordant_count=d,signed_count_right_minus_left=s,discordance_rate=rate(d,n),signed_difference=rate(s,n),completion_count=k) for (d,s),k in sorted(h.items())])
def audit(req):
 need(type(req) is dict and set(req)=={'discordance_request','discordance_stdout_sha256','unresolved_cells','mode'} and req['mode']==MODE and len(canon(req))<=MAX_INPUT)
 q=req['discordance_request'];need(type(q) is dict and len(canon(q))<=524288)
 decl=req['unresolved_cells'];need(type(decl) is list and len(decl)<=MAX_U);want=set()
 for v in decl:
  need(type(v) is dict and set(v)=={'stratum_id','row_ordinal','side','kind'} and type(v['stratum_id']) is str and type(v['row_ordinal']) is int and 0<=v['row_ordinal']<256 and v['side'] in ('left','right') and v['kind'] in ('absent','null'))
  key=(v['stratum_id'],v['row_ordinal'],v['side'],v['kind']);need(key not in want);want.add(key)
 ar=actual(q,req['discordance_stdout_sha256'])
 hq=q['denominator_request'];f=hq['frontier_request'];a=hq['analyses'];names=[x['outcome_column'] for x in a];fields=[set(f['required_columns']+x['optional_columns']) for x in a]
 context=(fields[0]|fields[1])-set(names)
 need(len(a)==2 and names[0]!=names[1] and ar['analysis_ids']==[x['analysis_id'] for x in a] and ar['denominator_stdout_sha256']==q['denominator_stdout_sha256'] and ar['frontier_stdout_sha256']==hq['frontier_stdout_sha256'])
 gs=sorted(f['strata'],key=lambda x:x['stratum_id']);need([g['stratum_id'] for g in gs]==[x['stratum_id'] for x in ar['strata']])
 declared=set();results=[];total_u=0;total_n=0;pool=Counter({(0,0):1});observed_pool=Counter()
 for g,i in zip(gs,ar['strata']):
  sid=g['stratum_id'];rows=g['rows'];own=[{j for j,r in enumerate(rows) if all(observed(r,k) for k in fs)} for fs in fields];l,r=own;shared=l&r
  need(i['membership']==dict(both=len(shared),left_only=len(l-r),right_only=len(r-l),neither=len(rows)-len(l|r)))
  st=[Counter(status(row,k) for row in rows) for k in names];need(i['outcome_states']==[{k:x[k] for k in ('absent','null','observed')} for x in st])
  ctx=[(j,row) for j,row in enumerate(rows) if all(observed(row,k) for k in context)]
  observed_cells=Counter();h=Counter({(0,0):1});kinds=Counter();actual_shared=set();u=0
  for j,row in ctx:
   opts=[];all_known=True
   for side,k in zip(('left','right'),names):
    st=status(row,k)
    if st=='observed':need(type(row[k]) is bool);opts.append((row[k],))
    else:all_known=False;u+=1;kinds[st]+=1;declared.add((sid,j,side,st));opts.append((False,True))
   if all_known:
    actual_shared.add(j);observed_cells[('t' if opts[0][0] else 'f')+('t' if opts[1][0] else 'f')]+=1
   # Local row possibilities then exact convolution. No full assignments stored.
   local=Counter((int(lv!=rv),int(rv)-int(lv)) for lv,rv in itertools.product(*opts))
   need(total_u+u<=MAX_U);h=convolve(h,local)
  need(actual_shared==shared and pair_measure(observed_cells)==i['paired'])
  observed_pool.update(observed_cells);total_n+=len(ctx);total_u+=u;pool=convolve(pool,h)
  results.append(dict(stratum_id=sid,context_excluded_rows=len(rows)-len(ctx),unresolved_kind_counts={k:kinds[k] for k in ('absent','null')},observed_common=i['paired'],scenario=support(len(ctx),h,u)))
 need(declared==want and total_u==len(want)<=MAX_U and pair_measure(observed_pool)==ar['pooled'])
 return dict(schema='pocket.lattice.l06.paired_unknown_sensitivity.v1',request_sha256=sha(canon(req)),discordance_stdout_sha256=req['discordance_stdout_sha256'],mode=MODE,analysis_ids=ar['analysis_ids'],strata=results,observed_pooled=ar['pooled'],observed_fixed_reference=ar['reference'],pooled_scenario=support(total_n,pool,total_u),scope='Only explicitly declared absent/null Boolean outcomes on rows with all nominated non-outcome fields observed are hypothetical. Completion counts not probabilities; observed summaries separate, no hypothetical standardization, selection, imputation or population inference.',individual_rows_disclosed=False,imputation_performed=False,completion_selected=False,population_inference_verified=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
  q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no)
  out=canon(audit(q))+b'\n';need(len(out)<=MAX_OUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):print('{"error":"INVALID_PAIRED_SENSITIVITY"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
