"""Exact conditional hypothetical two-metric support, no assignments returned."""
import hashlib,itertools,json,math,sys,subprocess,operator
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l10/eligibility-count-profile/profile.py",9012,"b5dd6addefe0d419b379c92e7f0bea6ebf10ab367919ad627e1188143f6e0783"),
("portable_lattice/l10/one-bit-sensitivity/sensitivity.py",12398,"ba3f0ae9f429ec146fac2ba196c8edc0b69f3c1a6dc53782dbff071a59a8056c"),
("portable_lattice/l10/bounds/eligibility_bounds.py",5831,"cb301dbca836d3400b0cd1126a0c5ea8de277a681de68089f2832dd82950e4f8"),
("portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py",8236,"eb9037cbdd40d1346bb7a0df74d79064eeb4a12416a33021b2ccc5f13413667b"),
("portable_lattice/l10/joint-feasibility/joint_feasibility.py",10217,"e3f2376b9b06db85822ae390b4175057bd04f25b3f7bf05b3ee93bdb2a9d9f05"),
("portable_lattice/l10/multi-metric-joint/multi_metric.py",11602,"4ecabdaa7bde3d810e5da1006733dec812662138d49ed447b21742d09fd0c80b"),
("portable_lattice/l10/survey_flow.py",6051,"de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d"))
MAX_INPUT=1048576+2048
MAX_OUTPUT=1048576
LABELS=("pass","fail","undefined")
COORDS=("before_rate","after_rate","change")
ORDER=("shared","before_occurrence","after_occurrence")
OPS={"<":operator.lt,"<=":operator.le,"==":operator.eq,">=":operator.ge,">":operator.gt}
def require(x):
 if not x:raise ValueError("INVALID_CONDITIONAL_RATE_SUPPORT")
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def pins():
 out=[]
 for rel,n,h in PINS:
  p=ROOT/rel;require(not p.is_symlink())
  with p.open("rb") as f:b=f.read(n+1)
  require(len(b)==n and sha(b)==h);out.append((p,b))
 return out
try:
 p,b=pins()[0];F=ModuleType("_l10_reviewed_F");F.__file__=str(p);exec(compile(b,str(p),"exec",dont_inherit=True),F.__dict__)
except (ValueError,ImportError,OSError,SyntaxError):
 if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
 raise
def label(v):return "undefined" if v is None else "pass" if v else "fail"
def counts(c):return {k:c[k] for k in LABELS}
def vectors(spec,metrics):
 # Direct independently constructed fixed and variable contributions
 # from source rows, not F's _variables or reported documents.
 shared=set(spec["shared_unknown_ids"]);base=[0]*8;parts={}
 for w,wave in enumerate(spec["waves"]):
  for r in wave["records"]:
   if r["eligibility"]=="ineligible":continue
   if r["eligibility"]=="eligible":v=base
   else:
    require(r["eligibility"]=="unknown")
    key=(0 if r["id"] in shared else w+1,r["id"]);v=parts.setdefault(key,[0]*8)
   for j,m in enumerate(metrics):
    name=m["metric"]
    if not name.startswith("invited_") or r["invited"]:
     v[j*4+w*2+1]+=1
     if r["invited"] and (r["response_status"]=="complete" or ("nonexcluded" in name and r["response_status"]=="partial")):v[j*4+w*2]+=1
 require(len(parts)<=12);p=[(k[0],v) for k,v in sorted(parts.items())]
 ns=[sum(k==i for k,_ in p) for i in range(3)]
 return base,p,ns
def rates(v,metrics):
 result=[];groups=[];flags=[]
 for j,m in enumerate(metrics):
  a,b,c,d=v[4*j:4*j+4]
  x=Fraction(a,b) if b else None;y=Fraction(c,d) if d else None
  delta=y-x if x is not None and y is not None else None;row=[x,y,delta]
  result.append(row)
  z=dict(zip(COORDS,row));tests=[None if delta is None else OPS[t["op"]](z[t["target"]],Fraction(t["value"])) for t in m["constraints"]]
  flags.append(tests);groups.append(None if delta is None else all(tests))
 return result,groups,flags,None if None in groups else all(groups)
def bucket(metrics):
 return dict(n=0,j=Counter(),m=[Counter(),Counter()],c=[[Counter() for _ in t["constraints"]] for t in metrics],p=Counter(),lo=[None]*4,hi=[None]*4)
def update(b,v,g,t,j):
 b["n"]+=1;b["j"][label(j)]+=1
 for i in range(2):
  b["m"][i][label(g[i])]+=1
  for k,x in enumerate(t[i]):b["c"][i][k][label(x)]+=1
 den=[v[i] for i in (1,3,5,7)];b["p"][tuple(x>0 for x in den)]+=1
 for i,x in enumerate(den):
  b["lo"][i]=x if b["lo"][i] is None else min(b["lo"][i],x)
  b["hi"][i]=x if b["hi"][i] is None else max(b["hi"][i],x)
def strata_out(b,k,metrics):
 return dict(eligible_unknown_counts=list(k),assignment_count=b["n"],joint_counts=counts(b["j"]),
    metric_counts=[dict(metric=m["metric"],counts=counts(b["m"][i]),constraint_counts=[counts(x) for x in b["c"][i]]) for i,m in enumerate(metrics)],
    denominator_patterns=[dict(denominator_positive=list(k),assignment_count=v) for k,v in sorted(b["p"].items())],
    denominator_bounds=[dict(position=k,minimum=b["lo"][i],maximum=b["hi"][i]) for i,k in enumerate(("metric_1_before","metric_1_after","metric_2_before","metric_2_after"))])
def audit(req):
 pins();exact(req,("profile_request","profile_stdout_sha256","eligibility_count_intervals"));require(len(canon(req))<=MAX_INPUT)
 limits=req["eligibility_count_intervals"];require(type(limits) is list and len(limits)==3)
 for x in limits:
  exact(x,("minimum","maximum"));require(type(x["minimum"]) is int and type(x["maximum"]) is int and 0<=x["minimum"]<=x["maximum"]<=12)
 q=req["profile_request"];f=F.audit(q);require(sha(canon(f)+b"\n")==req["profile_stdout_sha256"])
 require(f["schema"]=="pocket.lattice.l10.eligibility_count_profile.v1" and f["eligibility_count_order"]==list(ORDER) and f["input_sha256"]==sha(canon(q)))
 c=q["joint_request"];metrics=c["metrics"];base,parts,ns=vectors(c["coupled_request"],metrics)
 require(ns==f["variable_counts"]);buckets={}
 cond=0;joint=Counter();marginal=[[set(),set(),set()] for _ in range(2)];defined=[[0]*3 for _ in range(2)];pairs=set()
 for bits in itertools.product((0,1),repeat=len(parts)):
  k=[0]*3;v=base[:]
  for bit,(kind,x) in zip(bits,parts):
   if bit:k[kind]+=1;v=[a+b for a,b in zip(v,x)]
  kk=tuple(k);r,g,t,j=rates(v,metrics)
  if kk not in buckets:buckets[kk]=bucket(metrics)
  update(buckets[kk],v,g,t,j)
  if not all(x["minimum"]<=i<=x["maximum"] for x,i in zip(limits,k)):continue
  cond+=1;joint[label(j)]+=1
  for a in range(2):
   for b in range(3):
    if r[a][b] is not None:marginal[a][b].add(r[a][b]);defined[a][b]+=1
  if j is not None:pairs.add((r[0][2],r[1][2]))
 report=[strata_out(v,k,metrics) for k,v in sorted(buckets.items())]
 require(report==f["strata"] and sum(x["assignment_count"] for x in report)==f["assignment_count"]==1<<len(parts))
 require(all(v["n"]==math.prod(math.comb(n,j) for n,j in zip(ns,k)) for k,v in buckets.items()))
 selected=[x for x in report if all(t["minimum"]<=i<=t["maximum"] for t,i in zip(limits,x["eligible_unknown_counts"]))]
 require(sum(x["assignment_count"] for x in selected)==cond==sum(joint.values()))
 require(sum(x["joint_counts"]["pass"] for x in selected)==joint["pass"] and sum(x["joint_counts"]["fail"] for x in selected)==joint["fail"] and sum(x["joint_counts"]["undefined"] for x in selected)==joint["undefined"])
 metric_support=[]
 for j,m in enumerate(metrics):
  coord={}
  for i,k in enumerate(COORDS):
   t=marginal[j][i];n=defined[j][i]
   coord[k]=dict(defined_assignment_count=n,undefined_assignment_count=cond-n,distinct_defined_values=len(t),minimum=str(min(t)) if t else None,maximum=str(max(t)) if t else None)
  metric_support.append(dict(metric=m["metric"],coordinates=coord))
 support=[len({t[j] for t in pairs}) for j in range(2)];cart=math.prod(support);require(len(pairs)<=cart)
 joint_defined=joint["pass"]+joint["fail"];require(len(pairs)<=joint_defined and bool(pairs)==bool(joint_defined))
 out=dict(schema="pocket.lattice.l10.conditional_rate_support.v1",scope="Explicit hypothetical eligibility cardinality window and exact attainable anonymous rate support; no individual or population inference.",
  request_sha256=sha(canon(req)),profile_stdout_sha256=req["profile_stdout_sha256"],eligibility_count_order=list(ORDER),eligibility_count_intervals=limits,full_assignment_count=f["assignment_count"],conditional_assignment_count=cond,conditional_stratum_count=len(selected),conditional_joint_counts=counts(joint),joint_defined_assignment_count=joint_defined,joint_undefined_assignment_count=joint["undefined"],
  status="empty_condition" if not cond else "joint_undefined_only" if not joint_defined else "partial_joint_defined" if joint["undefined"] else "joint_defined",
  metric_support=metric_support,joint_change_support=dict(distinct_joint_tuples=len(pairs),joint_defined_marginal_support_counts=support,marginal_cartesian_tuple_count=cart,unattainable_cartesian_tuple_count=cart-len(pairs)),
  actual_eligibility_inferred=False,assignment_selected=False,probability_estimated=False,population_inference_verified=False)
 require(len(canon(out))+1<=MAX_OUTPUT);return out
def integer(token):
 require(token in tuple(str(i) for i in range(13)));return int(token)
def main():
 try:
  require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
  q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=F.E.unique,parse_int=integer,parse_float=F.E.number,parse_constant=F.E.number)
  sys.stdout.buffer.write(canon(audit(q))+b"\n");return 0
 except (ValueError,TypeError,KeyError,IndexError,UnicodeError,RecursionError,OverflowError,OSError,subprocess.TimeoutExpired):
  print('{"error":"INVALID_CONDITIONAL_RATE_SUPPORT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
