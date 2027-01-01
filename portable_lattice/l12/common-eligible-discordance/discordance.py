"""Anonymous common eligible observation pairing over explicit hypothetical completions."""
import hashlib,itertools,json,os,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ("portable_lattice/l12/attrition.py",4857,"036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427"),
 ("portable_lattice/l12/roster-retention-bounds/retention_bounds.py",6774,"9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48"),
 ("portable_lattice/l12/coupled-retention/coupled_retention.py",8367,"303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df"),
 ("portable_lattice/l12/cross-horizon-joint/cross_horizon.py",9990,"b369d3f7b513fb8916eaf11b30e801788838c9473a353dccf853f839b8db98cc"),
 ("portable_lattice/l12/common-eligible-denominators/common_eligible.py",9917,"3c3d2c1e8da8193a54ae66477c2f292a5cd97566e88021dd7fdb63fd7b92fed2"),
)
ENTRY=PINS[-1][0];MAX_INPUT=524288+2048;MAX_OUTPUT=4*1024*1024;MAX_U=8
CELLS=('oo','om','mo','mm')
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError('INVALID_COMMON_DISCORDANCE')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(x):return hashlib.sha256(x).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(s!='-0' and len(s)<=17);v=int(s);need(abs(v)<=(1<<53)-1);return v
def no(_):raise ValueError('INVALID_COMMON_DISCORDANCE')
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
 with tempfile.TemporaryDirectory(prefix='l12-common-discordance-') as td:
  root=Path(td)
  for rel,b in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  proc=subprocess.run([sys.executable,'-I','-B',str(root/ENTRY)],input=canon(q),capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=90)
 need(proc.returncode==0 and not proc.stderr and len(proc.stdout)<=MAX_OUTPUT+1 and sha(proc.stdout)==pin)
 r=json.loads(proc.stdout);need(proc.stdout==canon(r)+b'\n' and r['schema']=='pocket.lattice.l12.common_eligible_denominators.v1' and r['request_sha256']==sha(canon(q)))
 return r
def compare(v,op,k):return None if v is None else {'<':v<k,'<=':v<=k,'==':v==k,'>=':v>=k,'>':v>k}[op]
def measure(o,e,m):return Fraction(o) if m=='observed_count' else Fraction(e) if m=='eligible_count' else Fraction(o,e) if e else None
def rate(o,e):need(0<=o<=e);return dict(observed=o,denominator=e,rate=str(Fraction(o,e)) if e else None)
def diff(a,b):return None if a['rate'] is None or b['rate'] is None else str(Fraction(b['rate'])-Fraction(a['rate']))
def sign(v):return 'unavailable' if v is None else 'equal' if Fraction(v)==0 else 'right_higher' if Fraction(v)>0 else 'left_higher'
def conjunction(flags):return None if None in flags else all(flags)
def marginal(key,idx,n):
 a,b,x,y,oo,om,mo,mm,flags=key;shared=oo+om+mo+mm;u=oo+om;v=oo+mo
 need(0<=shared<=min(a,b) and a+b-shared<=n)
 an=[dict(target_index=i,own=rate(c,d),common=rate(k,shared),exclusive=rate(c-k,d-shared)) for i,c,d,k in ((idx[0],x,a,u),(idx[1],y,b,v))]
 own=diff(an[0]['own'],an[1]['own']);common=diff(an[0]['common'],an[1]['common']);od,cd=sign(own),sign(common)
 kind='unavailable' if 'unavailable' in (od,cd) else 'same_direction' if od==cd else 'opposite_direction' if {od,cd}=={'left_higher','right_higher'} else 'tie_change'
 return dict(common_eligible=shared,left_only_eligible=a-shared,right_only_eligible=b-shared,neither_eligible=n-a-b+shared,analyses=an,own_rate_difference_right_minus_left=own,common_rate_difference_right_minus_left=common,own_direction=od,common_direction=cd,direction_comparison=kind,constraint_results=list(flags),conjunction_satisfied=conjunction(flags))
def paired(key):
 _,_,_,_,oo,om,mo,mm,_=key;n=oo+om+mo+mm;discordant=om+mo
 return dict(denominator=n,cells=dict(oo=oo,om=om,mo=mo,mm=mm),discordance_count=discordant,discordance_rate=str(Fraction(discordant,n)) if n else None,signed_difference=str(Fraction(mo-om,n)) if n else None)
def support(hist):
 count=sum(hist.values());undefined=hist.get(None,0);defined=sorted((k,v) for k,v in hist.items() if k is not None)
 return dict(completion_count=count,defined_common_count=count-undefined,undefined_common_count=undefined,rate_min=str(defined[0][0]) if defined else None,rate_max=str(defined[-1][0]) if defined else None,rate_support=[dict(rate=str(k),completion_count=v) for k,v in defined])
def audit(req):
 need(type(req) is dict and set(req)=={'common_request','common_stdout_sha256'} and len(canon(req))<=MAX_INPUT)
 gq=req['common_request'];need(type(gq) is dict and set(gq)=={'joint_request','joint_stdout_sha256','target_indices'} and len(canon(gq))<=524288+1024)
 ar=actual(gq,req['common_stdout_sha256']);q=gq['joint_request'];idx=gq['target_indices']
 need(ar['nominated_target_indices']==idx and ar['joint_stdout_sha256']==gq['joint_stdout_sha256'])
 panel=q['coupled_request']['panel'];waves=panel['selected_waves'];ids=sorted(panel['baseline_roster']);n=len(ids)
 need(n==ar['baseline_roster_count']<=64 and len(waves)<=8)
 pos={i:j for j,i in enumerate(ids)};wi={w:j for j,w in enumerate(waves)}
 base=[['U']*len(waves) for _ in ids]
 for r in panel['records']:
  if r['wave'] in wi:base[pos[r['id']]][wi[r['wave']]]='O' if r['observed'] else 'M' if r['eligible'] else 'I'
 unknown=[(i,j) for i,row in enumerate(base) for j,v in enumerate(row) if v=='U']
 need(len(unknown)==ar['unknown_cell_count']<=MAX_U and 3**len(unknown)==ar['independent_completion_count'])
 groups=[[(pos[c['id']],wi[c['wave']]) for c in g['cells']] for g in q['coupled_request']['equality_groups']]
 need(all(c in unknown for g in groups for c in g))
 targets=q['targets'];extended=Counter();classes=Counter()
 for values in itertools.product('OMI',repeat=len(unknown)):
  rows=[r.copy() for r in base]
  for (i,j),v in zip(unknown,values):rows[i][j]=v
  if any(len({rows[i][j]!='I' for i,j in g})!=1 for g in groups):continue
  observed=[];eligible=[];flags=[]
  # Independent per-trajectory prefix predicates, rather than G's wave set unions/intersections.
  for t in targets:
   k=wi[t['wave']];o=set();e=set()
   for i,row in enumerate(rows):
    prefix=row[:k+1];mode=t['mode']
    if mode=='repeat':is_o=prefix[-1]=='O';is_e=prefix[-1]!='I'
    elif mode=='by_horizon':is_o='O' in prefix;is_e=any(v!='I' for v in prefix)
    else:need(mode=='continuous');is_o=all(v=='O' for v in prefix);is_e=all(v!='I' for v in prefix)
    if is_o:o.add(i)
    if is_e:e.add(i)
   need(o<=e);observed.append(o);eligible.append(e);flags.append(compare(measure(len(o),len(e),t['measure']),t['op'],Fraction(t['value'])))
  l,r=idx;a,b=eligible[l],eligible[r];x,y=observed[l],observed[r];common=a&b;cc=Counter()
  for i in common:cc[('o' if i in x else 'm')+('o' if i in y else 'm')]+=1
  key=(len(a),len(b),len(x),len(y),*(cc[k] for k in CELLS),tuple(flags));extended[key]+=1;classes[conjunction(flags)]+=1
 need(sum(extended.values())==ar['coupled_completion_count'] and classes[True]==ar['joint_satisfying_completion_count'] and classes[False]==ar['all_defined_nonsatisfying_completion_count'] and classes[None]==ar['undefined_completion_count'])
 # Reconstruct every original G profile, including rates, original flags
 # and class, then compare all projected exact multiplicities.
 projected=Counter();result=[];allrates=Counter();thresholdrates=Counter()
 for key,count in sorted(extended.items(),key=lambda z:canon(z[0])):
  m=marginal(key,idx,n);projected[canon(m)]+=count;p=paired(key)
  need(p['signed_difference']==m['common_rate_difference_right_minus_left'] and p['denominator']==m['common_eligible'])
  rr=Fraction(p['discordance_rate']) if p['discordance_rate'] is not None else None;allrates[rr]+=count
  if m['conjunction_satisfied'] is True:thresholdrates[rr]+=count
  result.append(dict(**m,paired=p,completion_count=count))
 expected=Counter()
 for v in ar['profiles']:
  w=dict(v);count=w.pop('completion_count');expected[canon(w)]+=count
 need(projected==expected and sum(allrates.values())==ar['coupled_completion_count'] and sum(thresholdrates.values())==classes[True])
 return dict(schema='pocket.lattice.l12.common_eligible_discordance.v1',request_sha256=sha(canon(req)),common_stdout_sha256=req['common_stdout_sha256'],joint_stdout_sha256=ar['joint_stdout_sha256'],nominated_target_indices=idx,baseline_roster_count=n,unknown_cell_count=len(unknown),independent_completion_count=ar['independent_completion_count'],coupled_completion_count=ar['coupled_completion_count'],joint_satisfying_completion_count=classes[True],all_defined_nonsatisfying_completion_count=classes[False],undefined_completion_count=classes[None],profiles=result,support=dict(all_admissible=support(allrates),original_conjunction_satisfying=support(thresholdrates)),scope='Exact hypothetical same-common-eligible roster observation pairing under supplied selected-wave target modes and explicit equality only. Completion counts not probability, actual eligibility, dropout or population inference.',assignment_selected=False,actual_eligibility_inferred=False,actual_observation_inferred=False,individual_trajectories_disclosed=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
  q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
  out=canon(audit(q))+b'\n';need(len(out)<=MAX_OUTPUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):print('{"error":"INVALID_COMMON_DISCORDANCE"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
