"""Three explicit repeat-wave common eligibility under supplied hypothetical model."""
import hashlib,itertools,json,sys,subprocess
from collections import Counter
from fractions import Fraction
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l12/common-eligible-denominators/common_eligible.py",9917,"3c3d2c1e8da8193a54ae66477c2f292a5cd97566e88021dd7fdb63fd7b92fed2"),
("portable_lattice/l12/attrition.py",4857,"036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427"),
("portable_lattice/l12/roster-retention-bounds/retention_bounds.py",6774,"9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48"),
("portable_lattice/l12/coupled-retention/coupled_retention.py",8367,"303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df"),
("portable_lattice/l12/cross-horizon-joint/cross_horizon.py",9990,"b369d3f7b513fb8916eaf11b30e801788838c9473a353dccf853f839b8db98cc"))
MAX_INPUT=524288+1024
MAX_OUTPUT=4*1024*1024
def require(x):
 if not x:raise ValueError("INVALID_THREE_WAVE_SUPPORT")
def exact(x,ks):require(type(x) is dict and set(x)==set(ks))
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(v):return hashlib.sha256(canon(v)).hexdigest()
def pins():
 out=[]
 for rel,n,h in PINS:
  p=ROOT/rel;require(not p.is_symlink())
  with p.open("rb") as f:b=f.read(n+1)
  require(len(b)==n and hashlib.sha256(b).hexdigest()==h);out.append((p,b))
 return out
try:
 p,b=pins()[0];G=ModuleType("_l12_reviewed_G");G.__file__=str(p);exec(compile(b,str(p),"exec",dont_inherit=True),G.__dict__)
except (ValueError,ImportError,OSError,SyntaxError):
 if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
 raise
def measure(o,e,m):return Fraction(o) if m=="observed_count" else Fraction(e) if m=="eligible_count" else Fraction(o,e) if e else None
def flag(v,t):
 b=Fraction(t["value"]);return None if v is None else {"<":v<b,"<=":v<=b,"==":v==b,">=":v>=b,">":v>b}[t["op"]]
def conjunction(flags):return None if None in flags else all(flags)
def support(values):
 return dict(distinct_defined_values=len(values),minimum=str(min(values)) if values else None,maximum=str(max(values)) if values else None)
def summarize(profiles,roster):
 out=[];n=zero=0;den=Counter();rates=[set() for _ in range(3)];diffs=[set(),set()];all_obs=set()
 for (mask,obs,joint),count in sorted(profiles.items()):
  common=mask[7];require(sum(mask)==roster and 0<=joint<=min(obs) and all(0<=x<=common for x in obs))
  own=[sum(mask[m] for m in range(8) if m&(1<<i)) for i in range(3)]
  pair=[sum(mask[m] for m in range(8) if m&(1<<i) and m&(1<<j)) for i,j in ((0,1),(0,2),(1,2))]
  require(all(common<=x for x in pair) and all(x<=roster for x in own))
  if common:
   rr=[Fraction(x,common) for x in obs]
   for i,r in enumerate(rr):rates[i].add(r)
   for i in range(2):diffs[i].add(rr[i+1]-rr[i])
   all_obs.add(Fraction(joint,common))
  else:zero+=count
  n+=count;den[common]+=count
  out.append(dict(eligible_mask_counts=list(mask),own_eligible_counts=own,pairwise_eligible_counts=pair,common_eligible_count=common,common_observed_counts=list(obs),all_three_observed_count=joint,completion_count=count))
 require(sum(den.values())==n)
 return dict(completion_count=n,common_defined_completion_count=n-zero,common_undefined_completion_count=zero,common_denominator_counts=[dict(denominator=k,completion_count=v) for k,v in sorted(den.items())],
             common_rate_support=[support(v) for v in rates],adjacent_common_rate_difference_support=[support(v) for v in diffs],all_three_common_observed_rate_support=support(all_obs),profiles=out)
def audit(req):
 try:pins()
 except (ValueError,OSError):raise G.PinError("DEPENDENCY_MISMATCH") from None
 exact(req,("joint_request","joint_stdout_sha256","target_indices"));require(len(canon(req))<=MAX_INPUT)
 q=req["joint_request"];indices=req["target_indices"];targets=q["targets"]
 require(type(indices) is list and len(indices)==3 and all(type(i) is int and 0<=i<len(targets) for i in indices) and len(set(indices))==3)
 ar=G.actual(q,req["joint_stdout_sha256"])
 p=q["coupled_request"]["panel"];ids=set(p["baseline_roster"]);waves=p["selected_waves"];require(len(ids)==ar["baseline_roster_count"])
 require(all(targets[i]["mode"]=="repeat" for i in indices));js=[waves.index(targets[i]["wave"]) for i in indices];require(js==sorted(set(js)) and len(js)==3)
 base=[{} for _ in waves]
 for r in p["records"]:
  if r["wave"] in waves:base[waves.index(r["wave"])][r["id"]]="O" if r["observed"] else "M" if r["eligible"] else "I"
 u=[(j,i) for j in range(len(waves)) for i in sorted(ids) if i not in base[j]]
 require(len(u)==ar["unknown_cell_count"]<=8 and 3**len(u)==ar["independent_completion_count"])
 groups=[[(waves.index(x["wave"]),x["id"]) for x in g["cells"]] for g in q["coupled_request"]["equality_groups"]];require(all(c in u for g in groups for c in g))
 hist=Counter();allp=Counter();truep=Counter();classes=Counter();ind=[set() for _ in targets];coupled=[set() for _ in targets]
 for values in itertools.product("OMI",repeat=len(u)):
  rows=[r.copy() for r in base]
  for (j,i),v in zip(u,values):rows[j][i]=v
  obs=[{i for i,v in r.items() if v=="O"} for r in rows];elig=[{i for i,v in r.items() if v!="I"} for r in rows]
  pairs=[];flags=[]
  for j,t in enumerate(targets):
   k=waves.index(t["wave"]);mode=t["mode"]
   if mode=="repeat":o,e=obs[k],elig[k]
   elif mode=="by_horizon":o,e=set.union(*obs[:k+1]),set.union(*elig[:k+1])
   else:o,e=set.intersection(*obs[:k+1]),set.intersection(*elig[:k+1])
   require(o<=e<=ids);v=(len(o),len(e));pairs.append(v);ind[j].add(v);flags.append(flag(measure(*v,t["measure"]),t))
  if any(len({rows[j][i]!="I" for j,i in g})!=1 for g in groups):continue
  hist[tuple(pairs)]+=1;status=conjunction(flags);classes[status]+=1
  for j,v in enumerate(pairs):coupled[j].add(v)
  masks=Counter(sum(1<<i for i,j in enumerate(js) if person in elig[j]) for person in ids)
  common=set.intersection(*(elig[j] for j in js));co=tuple(len(common&obs[j]) for j in js);ao=len(common.intersection(*(obs[j] for j in js)))
  key=(tuple(masks[m] for m in range(8)),co,ao);require(len(common)==masks[7])
  for i,j in enumerate(js):require(sum(masks[m] for m in range(8) if m&(1<<i))==len(elig[j]))
  allp[key]+=1
  if status is True:truep[key]+=1
 by={tuple(tuple(x) for x in r["observed_eligible_pairs"]):r for r in ar["joint_vectors"]}
 require(hist==Counter({k:r["completion_count"] for k,r in by.items()}) and sum(hist.values())==ar["coupled_completion_count"])
 for v,r in by.items():
  vals=[measure(*pair,t["measure"]) for pair,t in zip(v,targets)];f=[flag(x,t) for x,t in zip(vals,targets)]
  require(r["target_values"]==[None if x is None else str(x) for x in vals] and r["constraint_results"]==f and r["conjunction_satisfied"]==conjunction(f))
 require(classes[True]==ar["joint_satisfying_completion_count"] and classes[False]==ar["all_defined_nonsatisfying_completion_count"] and classes[None]==ar["undefined_completion_count"])
 for j,r in enumerate(ar["target_results"]):
  require(r["independent_observed_eligible_support"]==[list(x) for x in sorted(ind[j])] and r["coupled_observed_eligible_support"]==[list(x) for x in sorted(coupled[j])])
  defined=sum(v["completion_count"] for v in by.values() if v["constraint_results"][j] is not None)
  sat=sum(v["completion_count"] for v in by.values() if v["constraint_results"][j] is True)
  allsat=sum(v["completion_count"] for v in by.values() if v["conjunction_satisfied"] is not None and v["constraint_results"][j] is True)
  require(defined==r["defined_completion_count"] and sum(hist.values())-defined==r["undefined_completion_count"] and sat==r["satisfying_defined_completion_count"] and allsat==r["satisfying_all_defined_completion_count"])
 a=summarize(allp,len(ids));t=summarize(truep,len(ids));require(a["completion_count"]==ar["coupled_completion_count"] and t["completion_count"]==classes[True])
 out=dict(schema="pocket.lattice.l12.three_wave_common_support.v1",scope="Three explicit chronological repeat-wave common eligible hypothetical support, not actual eligibility or longitudinal population inference.",
          request_sha256=sha(req),joint_stdout_sha256=req["joint_stdout_sha256"],nominated_target_indices=indices,baseline_roster_count=len(ids),nominated_unknown_cell_count=sum(j in js for j,i in u),unknown_cell_count=len(u),independent_completion_count=ar["independent_completion_count"],coupled_completion_count=ar["coupled_completion_count"],
          original_conjunction_counts=dict(true=classes[True],false=classes[False],undefined=classes[None]),eligible_mask_order=list(range(8)),pairwise_index_order=[[0,1],[0,2],[1,2]],all_admissible=a,original_conjunction_true=t,
          actual_eligibility_inferred=False,assignment_selected=False,population_inference_verified=False,source_completeness_verified=False)
 require(len(canon(out))+1<=MAX_OUTPUT);return out
def main():
 try:
  require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
  q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=G.unique,parse_int=G.integer,parse_float=G.no,parse_constant=G.no)
  sys.stdout.buffer.write(canon(audit(q))+b"\n");return 0
 except G.PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):
  print('{"error":"INVALID_THREE_WAVE_SUPPORT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
