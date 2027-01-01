"""Anonymous exact eligibility-count strata over one supplied hypothetical C model."""
from collections import Counter,defaultdict
import hashlib,itertools,json,math,sys,tempfile,subprocess
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ("portable_lattice/l10/one-bit-sensitivity/sensitivity.py",12398,"ba3f0ae9f429ec146fac2ba196c8edc0b69f3c1a6dc53782dbff071a59a8056c"),
 ("portable_lattice/l10/bounds/eligibility_bounds.py",5831,"cb301dbca836d3400b0cd1126a0c5ea8de277a681de68089f2832dd82950e4f8"),
 ("portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py",8236,"eb9037cbdd40d1346bb7a0df74d79064eeb4a12416a33021b2ccc5f13413667b"),
 ("portable_lattice/l10/joint-feasibility/joint_feasibility.py",10217,"e3f2376b9b06db85822ae390b4175057bd04f25b3f7bf05b3ee93bdb2a9d9f05"),
 ("portable_lattice/l10/multi-metric-joint/multi_metric.py",11602,"4ecabdaa7bde3d810e5da1006733dec812662138d49ed447b21742d09fd0c80b"),
 ("portable_lattice/l10/survey_flow.py",6051,"de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d"),
)
MAX_INPUT=1048576+1024
MAX_OUTPUT=1048576
LABELS=("pass","fail","undefined")
STRATA_ORDER=("shared","before_occurrence","after_occurrence")
DENOMINATOR_ORDER=("metric_1_before","metric_1_after","metric_2_before","metric_2_after")
def require(ok):
 if not ok:raise ValueError("invalid_eligibility_count_profile")
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def _pins():
 saved=[]
 for rel,n,h in PINS:
  p=ROOT/rel;require(not p.is_symlink())
  with p.open("rb") as f:b=f.read(n+1)
  require(len(b)==n and hashlib.sha256(b).hexdigest()==h);saved.append((p,b))
 return saved
def _load():
 p,b=_pins()[0];m=ModuleType("_lattice_l10_v3_f_reviewed_E");m.__file__=str(p)
 exec(compile(b,str(p),"exec",dont_inherit=True),m.__dict__);return m
try:E=_load()
except (ValueError,OSError,ImportError,SyntaxError):
 if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
 raise
def _label(v):return "undefined" if v is None else "pass" if v is True else "fail"
def _counts(c):return {k:c[k] for k in LABELS}
def _contribution(row,w,metrics):
 vector=[0]*8
 for m,metric in enumerate(metrics):
  den=not metric.startswith("invited_") or row["invited"]
  num=den and row["invited"] and (row["response_status"]=="complete" or ("nonexcluded" in metric and row["response_status"]=="partial"))
  vector[4*m+2*w]=int(num);vector[4*m+2*w+1]=int(den)
 return vector
def _add(a,b):
 for i,v in enumerate(b):a[i]+=v
def _variables(spec,names):
 # Independent linked variable construction from actual C-validated input.
 # Each explicit shared id one bit over BOTH wave occurrences; all other
 # unknown incidences separate by wave, even matching literal id.
 fixed=[0]*8;shared=set(spec["shared_unknown_ids"]);vars={};seen=defaultdict(set)
 for w,wave in enumerate(spec["waves"]):
  for row in wave["records"]:
   if row["eligibility"]=="ineligible":continue
   v=_contribution(row,w,names)
   if row["eligibility"]=="eligible":_add(fixed,v);continue
   require(row["eligibility"]=="unknown")
   kind=0 if row["id"] in shared else w+1
   key=(kind,row["id"]);require(w not in seen[key]);seen[key].add(w)
   dest=vars.setdefault(key,[0]*8);_add(dest,v)
 require(all(s==({0,1} if k[0]==0 else {k[0]-1}) for k,s in seen.items()))
 require({k[1] for k in vars if k[0]==0}==shared and len(vars)<=12)
 return fixed,[(k[0],vars[k]) for k in sorted(vars)]
def _new_bucket(metrics):
 return dict(total=0,joint=Counter(),groups=[Counter(),Counter()],constraints=[[Counter() for _ in m["constraints"]] for m in metrics],patterns=Counter(),
   lo=[None]*4,hi=[None]*4)
def _update(bucket,vector,metrics):
 _,g,individual,joint=E.flags(vector,metrics);bucket["total"]+=1;bucket["joint"][_label(joint)]+=1
 for j in range(2):
  bucket["groups"][j][_label(g[j])]+=1
  for i,x in enumerate(individual[j]):bucket["constraints"][j][i][_label(x)]+=1
 den=[vector[i] for i in (1,3,5,7)];pattern=tuple(v>0 for v in den);bucket["patterns"][pattern]+=1
 for i,v in enumerate(den):
  bucket["lo"][i]=v if bucket["lo"][i] is None else min(bucket["lo"][i],v)
  bucket["hi"][i]=v if bucket["hi"][i] is None else max(bucket["hi"][i],v)
def _bucket_out(bucket,metrics,k):
 n=bucket["total"];require(n>0 and sum(bucket["joint"].values())==n and sum(bucket["patterns"].values())==n)
 for j in range(2):
  require(sum(bucket["groups"][j].values())==n and all(sum(c.values())==n for c in bucket["constraints"][j]))
 return dict(eligible_unknown_counts=list(k),assignment_count=n,joint_counts=_counts(bucket["joint"]),
  metric_counts=[dict(metric=m["metric"],counts=_counts(bucket["groups"][j]),constraint_counts=[_counts(c) for c in bucket["constraints"][j]]) for j,m in enumerate(metrics)],
  denominator_patterns=[dict(denominator_positive=list(p),assignment_count=v) for p,v in sorted(bucket["patterns"].items())],
  denominator_bounds=[dict(position=p,minimum=bucket["lo"][j],maximum=bucket["hi"][j]) for j,p in enumerate(DENOMINATOR_ORDER)])
def audit(req):
 checked=_pins();exact(req,("joint_request","joint_stdout_sha256"));require(len(E.canon(req))<=MAX_INPUT)
 c=req["joint_request"];exact(c,("coupled_request","metrics"));require(len(E.canon(c))<=1048576 and type(c["metrics"]) is list and len(c["metrics"])==2)
 metrics=c["metrics"];names=[m["metric"] for m in metrics];require(len(set(names))==2)
 # Actual C fixed literal producer from same validated held source buffers.
 # E is a reviewed validation helper only; no sensitivity/adjacency invoked.
 with tempfile.TemporaryDirectory(prefix="l10-eligibility-count-profile-") as tmp:
  root=Path(tmp)
  for p,raw in checked[1:]:
   q=root/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(raw)
  report=E.produce(root,c,req["joint_stdout_sha256"])
 fixed,variables=_variables(c["coupled_request"],names);ns=[sum(kind==j for kind,_ in variables) for j in range(3)]
 require(sum(ns)==len(variables))
 buckets={};hist=Counter()
 for bits in itertools.product((0,1),repeat=len(variables)):
  k=[0]*3;v=fixed[:]
  for bit,(kind,x) in zip(bits,variables):
   if bit:k[kind]+=1;_add(v,x)
  kk=tuple(k);vv=tuple(v);hist[vv]+=1
  if kk not in buckets:buckets[kk]=_new_bucket(metrics)
  _update(buckets[kk],vv,metrics)
 sat,defined=E.verify_report(report,c,hist);total=1<<len(variables)
 require(set(buckets)==set(itertools.product(*(range(n+1) for n in ns))) and len(buckets)<=125)
 strata=[];joint=Counter();patterns=Counter();groups=[Counter(),Counter()];ind=[[Counter() for _ in m["constraints"]] for m in metrics]
 for k,b in sorted(buckets.items()):
  expected=math.prod(math.comb(n,j) for n,j in zip(ns,k));require(b["total"]==expected)
  strata.append(_bucket_out(b,metrics,k));joint.update(b["joint"]);patterns.update(b["patterns"])
  for j in range(2):
   groups[j].update(b["groups"][j])
   for i,x in enumerate(b["constraints"][j]):ind[j][i].update(x)
 require(sum(joint.values())==total==report["assignment_count"] and joint["pass"]==sat and joint["pass"]+joint["fail"]==defined and joint["undefined"]==report["undefined_assignment_count"])
 require([dict(denominator_positive=list(p),assignment_count=v) for p,v in sorted(patterns.items())]==report["undefined_patterns"])
 for j,m in enumerate(report["metric_results"]):
  require(groups[j]["pass"]==m["satisfying_assignment_count"] and groups[j]["pass"]+groups[j]["fail"]==m["both_defined_assignment_count"])
  require([x["pass"] for x in ind[j]]==[x["satisfying_assignment_count"] for x in m["constraint_results"]])
 result=dict(schema="pocket.lattice.l10.eligibility_count_profile.v1",
 scope="Anonymous cardinality strata of explicitly supplied coupled synthetic hypothetical eligibility bits only; combinatorial counts, no actual assignment or population inference.",
 input_sha256=E.sha(E.canon(req)),joint_stdout_sha256=req["joint_stdout_sha256"],coupled_request_sha256=report["coupled_request_sha256"],reviewed_a_receipt_sha256=report["reviewed_a_receipt_sha256"],
 metric_order=names,eligibility_count_order=list(STRATA_ORDER),denominator_order=list(DENOMINATOR_ORDER),variable_counts=ns,assignment_count=total,joint_counts=_counts(joint),stratum_count=len(strata),strata=strata,
 assignment_selected=False,actual_eligibility_inferred=False,source_completeness_verified=False,probability_estimated=False,individual_ranking_performed=False)
 require(len(E.canon(result))+1<=MAX_OUTPUT);return result
def main():
 try:
  require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
  q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=E.unique,parse_int=E.number,parse_float=E.number,parse_constant=E.number)
  sys.stdout.buffer.write(E.canon(audit(q))+b"\n");return 0
 except (ValueError,TypeError,KeyError,IndexError,UnicodeError,RecursionError,OverflowError,OSError,subprocess.TimeoutExpired):
  print('{"error":"INVALID_ELIGIBILITY_COUNT_PROFILE"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
