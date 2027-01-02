"""Exact anonymous common eligible denominator profiles of hypothetical panel completions."""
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
)
ENTRY=PINS[-1][0];MAX_INPUT=524288+1024;MAX_OUTPUT=4*1024*1024;MAX_U=8
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError("INVALID_COMMON_ELIGIBLE")
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 out={}
 for k,v in pairs:need(k not in out);out[k]=v
 return out
def integer(s):need(s!="-0" and len(s)<=17);v=int(s);need(abs(v)<=(1<<53)-1);return v
def no(_):raise ValueError("INVALID_COMMON_ELIGIBLE")
def pinned():
 files=[]
 for rel,size,d in PINS:
  p=ROOT/rel
  try:
   if p.is_symlink():raise PinError("DEPENDENCY_MISMATCH")
   with p.open("rb") as f:b=f.read(size+1)
  except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
  if len(b)!=size or sha(b)!=d:raise PinError("DEPENDENCY_MISMATCH")
  files.append((rel,b))
 return files
def actual(q,pin):
 need(type(pin) is str and re.fullmatch("[0-9a-f]{64}",pin) is not None)
 files=pinned()
 with tempfile.TemporaryDirectory(prefix="l12-common-eligible-") as td:
  root=Path(td)
  for rel,b in files:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  p=subprocess.run([sys.executable,"-I","-B",str(root/ENTRY)],input=canon(q),capture_output=True,cwd=root,
       env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=60)
 need(p.returncode==0 and not p.stderr and len(p.stdout)<=MAX_OUTPUT+1 and sha(p.stdout)==pin)
 r=json.loads(p.stdout);need(p.stdout==canon(r)+b"\n" and r["schema"]=="pocket.lattice.l12.cross_horizon_joint.v1" and r["request_sha256"]==sha(canon(q)))
 return r
def cmp(v,op,k):
 return None if v is None else {"<":v<k,"<=":v<=k,"==":v==k,">=":v>=k,">":v>k}[op]
def measure(o,e,m):return Fraction(o) if m=="observed_count" else Fraction(e) if m=="eligible_count" else Fraction(o,e) if e else None
def rate(o,e):
 need(0<=o<=e);return dict(observed=o,denominator=e,rate=str(Fraction(o,e)) if e else None)
def diff(a,b):return str(Fraction(b["rate"])-Fraction(a["rate"])) if a["rate"] is not None and b["rate"] is not None else None
def sign(v):return "unavailable" if v is None else "equal" if Fraction(v)==0 else "right_higher" if Fraction(v)>0 else "left_higher"
def status(v):return None if None in v else all(v)

def audit(req):
 need(type(req) is dict and set(req)=={"joint_request","joint_stdout_sha256","target_indices"} and len(canon(req))<=MAX_INPUT)
 q=req["joint_request"];need(type(q) is dict and set(q)=={"coupled_request","targets"} and len(canon(q))<=524288 and type(q["targets"]) is list and 2<=len(q["targets"])<=4)
 idx=req["target_indices"];need(type(idx) is list and len(idx)==2 and all(type(i) is int and 0<=i<len(q["targets"]) for i in idx) and idx[0]!=idx[1])
 ar=actual(q,req["joint_stdout_sha256"])
 p=q["coupled_request"]["panel"];ids=set(p["baseline_roster"]);waves=p["selected_waves"];need(len(ids)==ar["baseline_roster_count"])
 # Independent wave-indexed observed/eligible sets. Unknowns explicitly
 # absent from caller selected panel cells; no inferred known status.
 base=[{} for _ in waves]
 for r in p["records"]:
  if r["wave"] in waves:
   j=waves.index(r["wave"]);base[j][r["id"]]="O" if r["observed"] else "M" if r["eligible"] else "I"
 unknown=[(j,i) for j,w in enumerate(waves) for i in sorted(ids) if i not in base[j]]
 need(len(unknown)==ar["unknown_cell_count"]<=MAX_U and 3**len(unknown)==ar["independent_completion_count"])
 groups=[[(waves.index(x["wave"]),x["id"]) for x in g["cells"]] for g in q["coupled_request"]["equality_groups"]]
 need(all(c in unknown for g in groups for c in g))
 targets=q["targets"];ind=[set() for _ in targets];coupled=[set() for _ in targets]
 hist=Counter();profiles=Counter();classes=Counter();case_count=0
 for values in itertools.product("OMI",repeat=len(unknown)):
  rows=[x.copy() for x in base]
  for (j,i),v in zip(unknown,values):rows[j][i]=v
  obs=[{i for i,v in r.items() if v=="O"} for r in rows];elig=[{i for i,v in r.items() if v!="I"} for r in rows]
  pairs=[];es=[];os=[];flags=[];vals=[]
  for t in targets:
   j=waves.index(t["wave"]);mode=t["mode"]
   if mode=="repeat":o,e=obs[j],elig[j]
   elif mode=="by_horizon":o,e=set.union(*obs[:j+1]),set.union(*elig[:j+1])
   else:o,e=set.intersection(*obs[:j+1]),set.intersection(*elig[:j+1])
   need(o<=e<=ids);os.append(o);es.append(e);pairs.append((len(o),len(e)))
   f=measure(len(o),len(e),t["measure"]);vals.append(None if f is None else str(f));flags.append(cmp(f,t["op"],Fraction(t["value"])))
  for j,pair in enumerate(pairs):ind[j].add(pair)
  if any(len({rows[j][i]!="I" for j,i in g})!=1 for g in groups):continue
  case_count+=1;hist[tuple(pairs)]+=1
  for j,pair in enumerate(pairs):coupled[j].add(pair)
  left,right=idx;x,y=es[left],es[right];shared=x&y
  o1,o2=os[left],os[right]
  mask=(len(x),len(y),len(shared),len(o1),len(o2),len(o1&shared),len(o2&shared),tuple(flags))
  profiles[mask]+=1;classes[status(flags)]+=1
 need(case_count==sum(hist.values())==sum(profiles.values())==ar["coupled_completion_count"])
 by_vec={tuple(tuple(p) for p in r["observed_eligible_pairs"]):r for r in ar["joint_vectors"]}
 need(hist==Counter({k:v["completion_count"] for k,v in by_vec.items()}))
 for vector,r in by_vec.items():
  vals=[measure(*pair,t["measure"]) for pair,t in zip(vector,targets)]
  flags=[cmp(v,t["op"],Fraction(t["value"])) for v,t in zip(vals,targets)]
  need(r["target_values"]==[None if v is None else str(v) for v in vals] and r["constraint_results"]==flags and r["conjunction_satisfied"]==status(flags))
 need(classes[True]==ar["joint_satisfying_completion_count"] and classes[False]==ar["all_defined_nonsatisfying_completion_count"] and classes[None]==ar["undefined_completion_count"])
 for j,r in enumerate(ar["target_results"]):
  need(r["independent_observed_eligible_support"]==[list(x) for x in sorted(ind[j])] and r["coupled_observed_eligible_support"]==[list(x) for x in sorted(coupled[j])])
  defined=sum(v["completion_count"] for v in by_vec.values() if v["constraint_results"][j] is not None)
  satisfying=sum(v["completion_count"] for v in by_vec.values() if v["constraint_results"][j] is True)
  all_defined_sat=sum(v["completion_count"] for v in by_vec.values() if v["conjunction_satisfied"] is not None and v["constraint_results"][j] is True)
  need(defined==r["defined_completion_count"] and case_count-defined==r["undefined_completion_count"] and satisfying==r["satisfying_defined_completion_count"] and all_defined_sat==r["satisfying_all_defined_completion_count"])
 result=[]
 for key,count in sorted(profiles.items(),key=lambda z:canon(z[0])):
  a,b,c,x,y,u,v,flags=key;need(0<=c<=min(a,b) and a+b-c<=len(ids))
  analyses=[]
  for nomination,d,n,o in ((idx[0],a,x,u),(idx[1],b,y,v)):
   analyses.append(dict(target_index=nomination,own=rate(n,d),common=rate(o,c),exclusive=rate(n-o,d-c)))
  own=diff(analyses[0]["own"],analyses[1]["own"]);common=diff(analyses[0]["common"],analyses[1]["common"])
  od,cd=sign(own),sign(common)
  kind="unavailable" if "unavailable" in (od,cd) else "same_direction" if od==cd else "opposite_direction" if {od,cd}=={"left_higher","right_higher"} else "tie_change"
  result.append(dict(common_eligible=c,left_only_eligible=a-c,right_only_eligible=b-c,neither_eligible=len(ids)-a-b+c,analyses=analyses,
      own_rate_difference_right_minus_left=own,common_rate_difference_right_minus_left=common,own_direction=od,common_direction=cd,direction_comparison=kind,
      constraint_results=list(flags),conjunction_satisfied=status(flags),completion_count=count))
 return dict(schema="pocket.lattice.l12.common_eligible_denominators.v1",request_sha256=sha(canon(req)),joint_stdout_sha256=req["joint_stdout_sha256"],
      coupled_retention_stdout_sha256=ar["coupled_retention_stdout_sha256"],nominated_target_indices=idx,baseline_roster_count=len(ids),
      unknown_cell_count=len(unknown),independent_completion_count=ar["independent_completion_count"],coupled_completion_count=case_count,
      joint_satisfying_completion_count=classes[True],all_defined_nonsatisfying_completion_count=classes[False],undefined_completion_count=classes[None],
      profiles=result,scope="Exact hypothetical common eligible-denominator comparison between two caller-nominated target modes/horizons. Counts not probabilities, actual status, population inference or actual dropout.",
      actual_eligibility_inferred=False,assignment_selected=False,source_completeness_verified=False)

def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
  q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
  out=canon(audit(q))+b"\n";need(len(out)<=MAX_OUTPUT);sys.stdout.buffer.write(out);return 0
 except PinError:
  print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):
  print('{"error":"INVALID_COMMON_ELIGIBLE"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
