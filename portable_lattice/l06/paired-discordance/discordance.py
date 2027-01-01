"""Exact observed paired Boolean contingency counts on explicitly nominated common support."""
import hashlib,json,math,os,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ('portable_lattice/l06/paired-outcome-denominators/denominators.py',9840,'24214f5ad3ade0d9e2bb47b94821972c8a998bc5e1c07af6722f44a6812c2497'),
 ('portable_lattice/l06/observed-frontier/observed_frontier.py',8842,'dcbe2e69008415d6f51a960e7ff0dad069be6f469476d25d0ecb1aad717a68ce'),
 ('portable_lattice/l06/missingness.py',6459,'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'),
)
H=PINS[0][0]
MAX_INPUT=524288
MAX_OUTPUT=1048576
CELLS=('tt','tf','ft','ff')
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError('INVALID_PAIRED_DISCORDANCE')
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def frac(x):return str(x) if x is not None else None
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=17);x=int(s);need(abs(x)<=(1<<53)-1);return x
def real(s):v=float(s);need(math.isfinite(v));return v
def nonfinite(_):raise ValueError('INVALID_PAIRED_DISCORDANCE')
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
def actual(q,expected):
 saved=pinned()
 with tempfile.TemporaryDirectory(prefix='l06-discordance-') as td:
  root=Path(td)
  for rel,b in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  proc=subprocess.run([sys.executable,'-I','-B',str(root/H)],input=canon(q),cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},capture_output=True,timeout=60)
  need(proc.returncode==0 and not proc.stderr and len(proc.stdout)<=MAX_OUTPUT and sha(proc.stdout)==expected)
  r=json.loads(proc.stdout);need(proc.stdout==canon(r)+b'\n')
  return r
def observed(row,k):return k in row and row[k] is not None
def states(rows,k):
 return dict(absent=sum(k not in r for r in rows),null=sum(k in r and r[k] is None for r in rows),observed=sum(observed(r,k) for r in rows))
def rate(rows,ids,name):
 need(all(type(rows[i][name]) is bool for i in ids))
 n=len(ids);t=sum(rows[i][name] is True for i in ids)
 return dict(denominator=n,true=t,false=n-t,rate=frac(Fraction(t,n)) if n else None)
def measure(c):
 n=sum(c.values());p={k:Fraction(c[k],n) for k in CELLS} if n else None
 return dict(denominator=n,cells={k:c[k] for k in CELLS},cell_rates={k:frac(p[k]) for k in CELLS} if p is not None else None,
             discordance_count=c['tf']+c['ft'],discordance_rate=frac(p['tf']+p['ft']) if p is not None else None,
             signed_difference=frac(p['ft']-p['tf']) if p is not None else None)
def audit(req):
 need(type(req) is dict and set(req)=={'denominator_request','denominator_stdout_sha256','weights'} and len(canon(req))<=MAX_INPUT)
 q=req['denominator_request'];pin=req['denominator_stdout_sha256']
 need(type(q) is dict and set(q)=={'frontier_request','frontier_stdout_sha256','analyses'} and type(pin) is str and re.fullmatch('[0-9a-f]{64}',pin) is not None)
 f=q['frontier_request'];need(type(f) is dict and set(f)=={'required_columns','candidates','strata'})
 groups=f['strata'];need(type(groups) is list and 1<=len(groups)<=4 and all(type(g) is dict and type(g.get('stratum_id')) is str and type(g.get('rows')) is list for g in groups) and sum(len(g['rows']) for g in groups)<=256)
 ids=[g['stratum_id'] for g in groups];need(len(set(ids))==len(ids))
 w=req['weights'];need(type(w) is list and len(w)==len(ids));weights={}
 for item in w:
  need(type(item) is dict and set(item)=={'stratum_id','weight'} and type(item['stratum_id']) is str and item['stratum_id'] in ids and item['stratum_id'] not in weights and type(item['weight']) is int and 0<=item['weight']<=1000000)
  weights[item['stratum_id']]=item['weight']
 total=sum(weights.values());need(total>0)
 h=actual(q,pin)
 need(h['schema']=='pocket.lattice.l06.paired_outcome_denominators.v1' and h['request_sha256']==sha(canon(q)) and h['snapshot_sha256']==sha(canon(f)) and h['frontier_stdout_sha256']==q['frontier_stdout_sha256'])
 analyses=q['analyses'];need(type(analyses) is list and len(analyses)==2)
 names=[x['outcome_column'] for x in analyses]
 fields=[sorted(set(f['required_columns']+x['optional_columns'])) for x in analyses]
 reports=[];pool=Counter();unavailable=[];weighted={k:Fraction(0) for k in CELLS}
 groups=sorted(groups,key=lambda g:g['stratum_id']);need([g['stratum_id'] for g in groups]==[s['stratum_id'] for s in h['strata']])
 for g,s in zip(groups,h['strata']):
  sid=g['stratum_id'];rows=g['rows'];ww=weights[sid]
  need(s['row_count']==len(rows))
  own=[{i for i,r in enumerate(rows) if all(observed(r,k) for k in ks)} for ks in fields]
  a,b=own;common=a&b
  membership=dict(both=len(common),left_only=len(a-b),right_only=len(b-a),neither=len(rows)-len(a|b));need(membership==s['membership'])
  allstates=[]
  for spec,ks,ii,name,up in zip(analyses,fields,own,names,s['analyses']):
   st=states(rows,name);allstates.append(st)
   need(all(not observed(r,name) or type(r[name]) is bool for r in rows))
   need(up['analysis_id']==spec['analysis_id'] and up['outcome_column']==name and sorted(up['complete_fields'])==ks and up['outcome_states']==st)
   need(up['own']==rate(rows,ii,name) and up['common']==rate(rows,common,name) and up['exclusive']==rate(rows,ii-common,name))
  c=Counter()
  for i in common:
   l,r=(rows[i][name] for name in names);need(type(l) is bool and type(r) is bool)
   c[('t' if l else 'f')+('t' if r else 'f')]+=1
  paired=measure(c);need(paired['denominator']==len(common))
  need(c['tt']+c['tf']==s['analyses'][0]['common']['true'] and c['tt']+c['ft']==s['analyses'][1]['common']['true'])
  need(paired['signed_difference']==s['common_rate_difference_right_minus_left'])
  pool.update(c)
  if ww:
   if not common:unavailable.append(sid)
   else:
    for k in CELLS:weighted[k]+=Fraction(ww*c[k],len(common)*total)
  reports.append(dict(stratum_id=sid,weight=ww,membership=membership,outcome_states=allstates,paired=paired))
 if unavailable:reference=dict(total_weight=total,unavailable_positive_weight_strata=unavailable,cell_rates=None,discordance_rate=None,signed_difference=None)
 else:
  need(sum(weighted.values())==1)
  reference=dict(total_weight=total,unavailable_positive_weight_strata=[],cell_rates={k:frac(weighted[k]) for k in CELLS},discordance_rate=frac(weighted['tf']+weighted['ft']),signed_difference=frac(weighted['ft']-weighted['tf']))
 return dict(schema='pocket.lattice.l06.paired_discordance.v1',request_sha256=sha(canon(req)),denominator_stdout_sha256=pin,frontier_stdout_sha256=h['frontier_stdout_sha256'],analysis_ids=[a['analysis_id'] for a in analyses],strata=reports,pooled=measure(pool),reference=reference,scope='Observed common complete pairs only; fixed caller reference weights, no silent renormalization. Descriptive counts, not population inference, causal inference, imputation or selection.',population_inference_verified=False,imputation_performed=False,actual_selection_performed=False,individual_rows_disclosed=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
  q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=nonfinite)
  r=canon(audit(q))+b'\n';need(len(r)<=MAX_OUTPUT);sys.stdout.buffer.write(r);return 0
 except PinError:sys.stderr.write('{"error":"DEPENDENCY_MISMATCH"}\n');return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):sys.stderr.write('{"error":"INVALID_PAIRED_DISCORDANCE"}\n');return 2
if __name__=='__main__':raise SystemExit(main())
