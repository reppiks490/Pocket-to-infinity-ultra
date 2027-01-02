"""Exact nested explicit selected-panel evidence and hypothetical gate refinement."""
import hashlib,itertools,json,operator,os,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
K='portable_lattice/l12/triple-common-support-gate/triple_gate.py'
PINS=((K,9599,'35a4247593a81d1dd4b8d9e48976c112cd1654f47791f2d2b40ef063cecc2912'),('portable_lattice/l12/three-wave-common-support/three_common.py',9652,'f8abb39b6480ca656d51aeee40df6bfbbb9794fc488684af6cfa00bf7637d361'),('portable_lattice/l12/common-eligible-denominators/common_eligible.py',9917,'3c3d2c1e8da8193a54ae66477c2f292a5cd97566e88021dd7fdb63fd7b92fed2'),('portable_lattice/l12/attrition.py',4857,'036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'),('portable_lattice/l12/roster-retention-bounds/retention_bounds.py',6774,'9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48'),('portable_lattice/l12/coupled-retention/coupled_retention.py',8367,'303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df'),('portable_lattice/l12/cross-horizon-joint/cross_horizon.py',9990,'b369d3f7b513fb8916eaf11b30e801788838c9473a353dccf853f839b8db98cc'))
LIMIT=2*(524288+4096)+4096
ORDER=['min_common_denominator','adjacent_difference_0_1','adjacent_difference_1_2','min_all_three_observed_rate']
class PinError(ValueError):pass
def need(v):
 if not v:raise ValueError('INVALID_EVIDENCE_REFINEMENT')
def exact(x,k):need(type(x) is dict and set(x)==set(k))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(s!='-0' and len(s)<=17);v=int(s);need(abs(v)<2**53);return v
def no(_):raise ValueError('INVALID_EVIDENCE_REFINEMENT')
def parse(raw):return json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
def pins():
 saved=[]
 for rel,n,h in PINS:
  try:
   p=ROOT/rel
   if p.is_symlink() or p.parent.is_symlink():raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  saved.append((rel,b))
 return saved
def actual(root,b):
 exact(b,('request','stdout_sha256'));h=b['stdout_sha256'];need(type(h) is str and re.fullmatch('[0-9a-f]{64}',h) is not None)
 q=b['request'];raw=canon(q)
 p=subprocess.run([sys.executable,'-I','-B',str(root/K)],input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=180)
 need(p.returncode==0 and not p.stderr and len(p.stdout)<=16384 and sha(p.stdout)==h)
 r=parse(p.stdout);need(canon(r)+b'\n'==p.stdout and r['schema']=='pocket.lattice.l12.triple_common_support_gate.v1' and r['request_sha256']==sha(raw) and r['three_wave_stdout_sha256']==q['three_wave_stdout_sha256'] and r['condition_order']==ORDER)
 need(all(r[k] is False for k in ('actual_eligibility_inferred','assignment_selected','rate_values_disclosed','population_inference_verified')))
 return r
def shape(q):
 exact(q,('three_wave_request','three_wave_stdout_sha256','min_common_denominator','adjacent_difference_ranges','min_all_three_observed_rate'))
 j=q['three_wave_request'];exact(j,('joint_request','joint_stdout_sha256','target_indices'));c=j['joint_request'];exact(c,('coupled_request','targets'));b=c['coupled_request'];exact(b,('panel','equality_groups'));p=b['panel'];exact(p,('baseline_roster','later_waves','selected_waves','records'))
 # Exact unchanged model, excluding only records and refreshed nested receipt pins.
 invariant=dict(policy={k:q[k] for k in ORDER if k in q},adjacent_difference_ranges=q['adjacent_difference_ranges'],target_indices=j['target_indices'],targets=c['targets'],equality_groups=b['equality_groups'],panel={k:v for k,v in p.items() if k!='records'})
 return p,b['equality_groups'],c['targets'],j['target_indices'],invariant
def records(p):
 out={}
 for r in p['records']:
  exact(r,('id','wave','eligible','observed'));need(type(r['id']) is str and type(r['wave']) is str and type(r['eligible']) is bool and type(r['observed']) is bool and (not r['observed'] or r['eligible']))
  k=(r['id'],r['wave']);need(k not in out);out[k]=r
 return out
def state(r):return 'O' if r['observed'] else 'M' if r['eligible'] else 'I'
def summarize(tally):
 total=sum(tally.values());zero=tally[None];defined=total-zero;marg=[sum(n for m,n in tally.items() if m is not None and m&(1<<i)) for i in range(4)];joint=tally[15]
 label='empty_domain' if not total else 'no_defined_common' if not defined else 'joint_supported' if joint else 'joint_unsupported'
 return dict(completion_count=total,defined_common=defined,undefined_common=zero,below_minimum_common=defined-marg[0],marginal_passing=marg,joint_passing=joint,joint_nonsatisfying=defined-joint,condition_mask_counts=[dict(mask=m,completion_count=tally[m]) for m in range(16) if tally[m]],classification=label,individually_attainable_joint_impossible=bool(defined and not joint and all(marg)))
def enumeration(q,p,groups,targets,indices,known,add):
 ids=p['baseline_roster'];waves=p['selected_waves'];need(type(ids) is list and len(ids)<=64 and type(waves) is list and len(set(ids))==len(ids) and len(set(waves))==len(waves))
 base=[[state(known[i,w]) if (i,w) in known else 'U' for w in waves] for i in ids]
 unknown=[(i,j) for i,r in enumerate(base) for j,v in enumerate(r) if v=='U'];need(len(unknown)<=8)
 resolved={(ids.index(i),waves.index(w)):state(r) for (i,w),r in add.items()};need(set(resolved)<=set(unknown))
 eq=[[(ids.index(x['id']),waves.index(x['wave'])) for x in g['cells']] for g in groups]
 need(not(set(resolved)&{k for g in eq for k in g}))
 ops={'<':operator.lt,'<=':operator.le,'==':operator.eq,'>=':operator.ge,'>':operator.gt};js=[waves.index(targets[i]['wave']) for i in indices]
 policy=q['adjacent_difference_ranges'];ranges=[(Fraction(x['minimum']),Fraction(x['maximum'])) for x in policy];minrate=Fraction(q['min_all_three_observed_rate']);floor=q['min_common_denominator']
 tallies={k:{s:Counter() for s in ('all_admissible','original_conjunction_true')} for k in ('before','retained','removed')}
 classes={k:Counter() for k in tallies}
 for combo in itertools.product('OMI',repeat=len(unknown)):
  rows=[r[:] for r in base]
  for (i,j),v in zip(unknown,combo):rows[i][j]=v
  if any(len({rows[i][j]!='I' for i,j in g})!=1 for g in eq):continue
  flags=[]
  for t in targets:
   j=waves.index(t['wave']);obs=den=0
   for r in rows:
    v=r[:j+1]
    if t['mode']=='repeat':a,b=v[-1]=='O',v[-1]!='I'
    elif t['mode']=='by_horizon':a,b='O' in v,any(x!='I' for x in v)
    else:a,b=all(x=='O' for x in v),all(x!='I' for x in v)
    obs+=a;den+=b
   val=Fraction(obs) if t['measure']=='observed_count' else Fraction(den) if t['measure']=='eligible_count' else Fraction(obs,den) if den else None
   flags.append(None if val is None else ops[t['op']](val,Fraction(t['value'])))
  label='undefined' if None in flags else 'true' if all(flags) else 'false'
  common=[r for r in rows if all(r[i]!='I' for i in js)];d=len(common);mask=None
  if d:
   rr=[Fraction(sum(r[j]=='O' for r in common),d) for j in js];diff=[rr[1]-rr[0],rr[2]-rr[1]];all3=Fraction(sum(all(r[j]=='O' for j in js) for r in common),d)
   passes=(d>=floor,ranges[0][0]<=diff[0]<=ranges[0][1],ranges[1][0]<=diff[1]<=ranges[1][1],all3>=minrate);mask=sum(1<<i for i,v in enumerate(passes) if v)
  keep=all(rows[i][j]==v for (i,j),v in resolved.items())
  for k in ('before','retained' if keep else 'removed'):
   classes[k][label]+=1;tallies[k]['all_admissible'][mask]+=1
   if label=='true':tallies[k]['original_conjunction_true'][mask]+=1
 for s in tallies['before']:need(tallies['before'][s]==tallies['retained'][s]+tallies['removed'][s])
 need(classes['before']==classes['retained']+classes['removed'])
 return tallies,{k:{x:v[x] for x in ('true','false','undefined')} for k,v in classes.items()},len(unknown)
def audit(q):
 exact(q,('before','after'));need(len(canon(q))<=LIMIT)
 for b in q.values():exact(b,('request','stdout_sha256'))
 b,a=q['before']['request'],q['after']['request'];p,g,t,ix,inv=shape(b);p2,_,_,_,inv2=shape(a);need(canon(inv)==canon(inv2))
 old,new=records(p),records(p2);need(set(old)<set(new) and all(canon(old[k])==canon(new[k]) for k in old))
 add={k:new[k] for k in set(new)-set(old)}
 need(all(i in p['baseline_roster'] and w in p['selected_waves'] for i,w in add) and not(set(add)&{(c['id'],c['wave']) for x in g for c in x['cells']}))
 held=pins()
 with tempfile.TemporaryDirectory(prefix='l12-evidence-refinement-') as d:
  root=Path(d)
  for rel,raw in held:
   f=root/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(raw)
  before=actual(root,q['before']);after=actual(root,q['after'])
 h,classes,u=enumeration(b,p,g,t,ix,old,add);need(before['original_conjunction_counts']==classes['before'] and after['original_conjunction_counts']==classes['retained'])
 out={}
 for s in h['before']:
  x,y,z=(summarize(h[k][s]) for k in ('before','retained','removed'))
  need(canon(x)==canon(before['domains'][s]) and canon(y)==canon(after['domains'][s]))
  lost=[i for i in range(4) if x['marginal_passing'][i] and not y['marginal_passing'][i]]
  out[s]=dict(before=x,retained=y,removed=z,joint_support_eliminated=bool(x['joint_passing'] and not y['joint_passing']),lost_condition_ordinals=lost,lost_defined_masks=[i for i in range(16) if h['before'][s][i] and not h['retained'][s][i]])
 return dict(schema='pocket.lattice.l12.explicit_evidence_refinement.v1',scope='Exact nested supplied synthetic records and mathematical completion partition, not eligibility inference or population.',additional_explicit_cells=len(add),before_unknown_cells=u,after_unknown_cells=u-len(add),original_conjunction_counts=classes,domains=out,retained_subset_verified=True,actual_eligibility_inferred=False,assignment_selected=False,probability_inferred=False,raw_ids_disclosed=False,population_inference_verified=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT)
  b=canon(audit(parse(raw)))+b'\n';need(len(b)<=65536);sys.stdout.buffer.write(b);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError,ZeroDivisionError):print('{"error":"INVALID_EVIDENCE_REFINEMENT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
