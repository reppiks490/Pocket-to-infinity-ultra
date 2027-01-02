"""Fixed exact caller threshold support over actual H synthetic completion profiles."""
import hashlib,json,os,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
('portable_lattice/l12/attrition.py',4857,'036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'),
('portable_lattice/l12/roster-retention-bounds/retention_bounds.py',6774,'9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48'),
('portable_lattice/l12/coupled-retention/coupled_retention.py',8367,'303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df'),
('portable_lattice/l12/cross-horizon-joint/cross_horizon.py',9990,'b369d3f7b513fb8916eaf11b30e801788838c9473a353dccf853f839b8db98cc'),
('portable_lattice/l12/common-eligible-denominators/common_eligible.py',9917,'3c3d2c1e8da8193a54ae66477c2f292a5cd97566e88021dd7fdb63fd7b92fed2'),
('portable_lattice/l12/common-eligible-discordance/discordance.py',10196,'6e98ad8780b2565f5cbd3efdf4325301f485a2011a9551f76b56bb3cacb66fd5'))
MAX_INPUT=524288+4096;MAX_OUTPUT=4*1024*1024
def need(x):
 if not x:raise ValueError()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):
 need(s!='-0' and len(s)<=17);n=int(s);need(abs(n)<2**53);return n
def no(_):raise ValueError()
def parse(b):return json.loads(b.decode('utf8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
def count(v,hi=6561):need(type(v) is int and 0<=v<=hi);return v
def fraction(s,lo,hi):
 need(type(s) is str and re.fullmatch(r'(?:0|-?[1-9][0-9]{0,9})(?:/[1-9][0-9]{0,9})?',s) is not None)
 v=Fraction(s);need(abs(v.numerator)<=10**9 and v.denominator<=10**9 and lo<=v<=hi);return v
def pins():
 out=[]
 for r,n,h in PINS:
  p=ROOT/r;need(not p.is_symlink())
  with p.open('rb') as f:b=f.read(n+1)
  need(len(b)==n and sha(b)==h);out.append((r,b))
 return out
def actual(q,pin):
 need(type(pin) is str and re.fullmatch('[0-9a-f]{64}',pin) is not None)
 raw=canon(q);need(len(raw)<=524288+2048);blobs=pins()
 with tempfile.TemporaryDirectory(prefix='l12-support-') as t:
  root=Path(t)
  for r,b in blobs:
   p=root/r;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  p=subprocess.run([sys.executable,'-I','-B',str(root/PINS[-1][0])],input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=120)
 need(p.returncode==0 and not p.stderr and len(p.stdout)<=MAX_OUTPUT+1 and sha(p.stdout)==pin)
 r=parse(p.stdout);need(canon(r)+b'\n'==p.stdout and r['schema']=='pocket.lattice.l12.common_eligible_discordance.v1' and r['request_sha256']==sha(raw));return r
def histogram(h):
 n=sum(h.values());u=h[None];defined=sorted((k,v) for k,v in h.items() if k is not None)
 return dict(completion_count=n,defined_common_count=n-u,undefined_common_count=u,rate_min=str(defined[0][0]) if defined else None,rate_max=str(defined[-1][0]) if defined else None,rate_support=[dict(rate=str(k),completion_count=v) for k,v in defined])
def gate(q):
 need(type(q) is dict and set(q)=={'discordance_request','discordance_stdout_sha256','min_common_denominator','max_discordance','min_signed_difference'} and len(canon(q))<=MAX_INPUT)
 d=count(q['min_common_denominator'],64);need(d>=1);m=fraction(q['max_discordance'],0,1);s=fraction(q['min_signed_difference'],-1,1)
 h=actual(q['discordance_request'],q['discordance_stdout_sha256']);n=count(h['baseline_roster_count'],64);total=count(h['coupled_completion_count'])
 allhist=Counter();truehist=Counter();classes=Counter();marg=Counter();joint=zero=positive=below=0;seen=set()
 need(type(h['profiles']) is list and 1<=len(h['profiles'])<=total)
 for p in h['profiles']:
  k=count(p['completion_count']);need(k>0);profile=dict(p);profile.pop('completion_count');key=canon(profile);need(key not in seen);seen.add(key)
  flags=p['constraint_results'];need(type(flags) is list and 2<=len(flags)<=4 and all(v is None or type(v) is bool for v in flags));status=None if None in flags else all(flags)
  need(p['conjunction_satisfied'] is status);classes[status]+=k
  z=p['paired'];cells=z['cells'];need(type(cells) is dict and set(cells)=={'oo','om','mo','mm'})
  oo,om,mo,mm=(count(cells[x],n) for x in ('oo','om','mo','mm'));den=oo+om+mo+mm;need(den<=n and den==count(z['denominator'],n)==count(p['common_eligible'],n))
  need(om+mo==count(z['discordance_count'],n));rate=Fraction(om+mo,den) if den else None;sign=Fraction(mo-om,den) if den else None
  need(z['discordance_rate']==(str(rate) if den else None) and z['signed_difference']==(str(sign) if den else None) and p['common_rate_difference_right_minus_left']==z['signed_difference'])
  for a,num in zip(p['analyses'],(oo+om,oo+mo)):
   r=a['common'];need(count(r['denominator'],n)==den and count(r['observed'],n)==num and r['rate']==(str(Fraction(num,den)) if den else None))
  need(len(p['analyses'])==2)
  allhist[rate]+=k
  if status is not True:continue
  truehist[rate]+=k
  if not den:zero+=k;continue
  positive+=k;flags2=(den>=d,rate<=m,sign>=s)
  if not flags2[0]:below+=k
  for name,b in zip(('denominator','discordance','signed_difference'),flags2):
   if b:marg[name]+=k
  if all(flags2):joint+=k
 need(sum(classes.values())==total and classes[True]==count(h['joint_satisfying_completion_count']) and classes[False]==count(h['all_defined_nonsatisfying_completion_count']) and classes[None]==count(h['undefined_completion_count']))
 need(histogram(allhist)==h['support']['all_admissible'] and histogram(truehist)==h['support']['original_conjunction_satisfying'] and zero+positive==classes[True] and marg['denominator']+below==positive)
 marg={k:marg[k] for k in ('denominator','discordance','signed_difference')};need(joint<=min(marg.values()))
 label='no_original_satisfying' if not classes[True] else 'no_defined_common' if not positive else 'joint_supported' if joint else 'joint_unsupported'
 return dict(schema='pocket.lattice.l12.common_support_gate.v1',admissible=total,original_satisfying=classes[True],original_nonsatisfying=classes[False],original_undefined=classes[None],zero_common=zero,positive_common=positive,below_minimum_common=below,marginal_passing=marg,joint_passing=joint,joint_nonsatisfying=positive-joint,classification=label,individually_attainable_joint_impossible=bool(positive and not joint and all(marg.values())),assignment_selected=False,actual_eligibility_inferred=False,actual_observation_inferred=False,individual_trajectories_disclosed=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
  out=canon(gate(parse(raw)))+b'\n';need(len(out)<=4096);sys.stdout.buffer.write(out);return 0
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError,ZeroDivisionError):
  print('{"error":"INVALID_COMMON_SUPPORT_GATE"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
