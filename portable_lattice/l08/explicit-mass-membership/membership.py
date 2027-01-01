"""Caller supplied explicit whole-vector membership, anonymous diagnostics only."""
import hashlib,itertools,json,math,sys,subprocess
from collections import Counter
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l08/grouped-target-constraints/grouped_constraints.py",7817,"2096a314c90c18dfb8ad91aab0c20d2cf2d1e4b7fc80d5287020fbac93231739"),
("portable_lattice/l08/crosswalk.py",6323,"c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee"),
("portable_lattice/l08/common-mass/common_mass.py",8339,"721b6ff4fb3832d0e6e8e8e6d3fba18dc77ace8814144a451e657000fc50451f"),
("portable_lattice/l08/reverse-mass-bounds/reverse_mass_bounds.py",7688,"0385bfdbf03aa3c24993423b1d0f323fda0a81c5553d96aee1ce79eafad622c7"),
("portable_lattice/l08/target-interval-reconciliation/interval_reconciliation.py",8107,"803073ddfddcce88c4fd8629c99efe115b4642cc6fdda16b2270184eade14681"))
SIDES=("before","after")
MAX=(1<<63)-1
MAX_INPUT=524288+4096
MAX_OUTPUT=262144
def require(x):
 if not x:raise ValueError("INVALID_EXPLICIT_MASS_MEMBERSHIP")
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
 p,b=pins()[0];A=ModuleType("_l08_reviewed_grouped_A");A.__file__=str(p);exec(compile(b,str(p),"exec",dont_inherit=True),A.__dict__)
except (ValueError,ImportError,OSError,SyntaxError):
 if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
 raise
def ident(x):
 t={bool:"boolean",int:"integer",float:"real",str:"string"}.get(type(x));require(t is not None)
 if t=="real":require(math.isfinite(x) and not(x==0 and math.copysign(1,x)<0))
 if t=="integer":require(x.bit_length()<=2048)
 if t=="string":require(len(x.encode("utf-8","strict"))<=512)
 return t,x
def tag(k):return dict(type=k[0],value=str(k[1]) if k[0]=="integer" else k[1])
def audit(req):
 pins();exact(req,("grouped_request","grouped_receipt_sha256","proposal"));require(len(canon(req))<=MAX_INPUT)
 q=req["grouped_request"];a=A.audit(q);require(sha(a)==req["grouped_receipt_sha256"] and a["request_sha256"]==sha(q) and a["schema"]=="pocket.lattice.l08.grouped_target_constraints.v1")
 g=q["interval_request"];c=g["common_request"]
 ranges={ident(x["category"]):(x["lower"],x["upper"]) for x in c["source_bounds"]};keys=sorted(ranges);require(1<=len(keys)<=6)
 target={s:sorted(ident(x) for x in c[s]["mapping"]["target_vocab"]) for s in SIDES}
 maps={s:{ident(e["source"]):ident(e["target"]) for e in c[s]["mapping"]["edges"]} for s in SIDES}
 require(all(set(maps[s])==set(keys) for s in SIDES))
 orig={s:{ident(x["category"]):x["count"] for x in c[s]["target_totals"]} for s in SIDES}
 iv={s:{ident(x["category"]):(x["lower"],x["upper"]) for x in g["target_intervals"][s]} for s in SIDES}
 total=g["total_mass_interval"]
 rules=[(r["name"],r["side"],sorted(ident(x) for x in r["categories"]),r["lower"],r["upper"]) for r in q["constraints"]]
 def evaluate(v):
  # Independent mapped partition summation; no direct use of upstream preimage loops.
  d={s:dict.fromkeys(target[s],0) for s in SIDES}
  for k,n in zip(keys,v):
   for s in SIDES:d[s][maps[s][k]]+=n
  mass=sum(v);require(all(sum(d[s].values())==mass for s in SIDES))
  ex={s:sum(d[s][t]!=n for t,n in orig[s].items()) for s in SIDES}
  inter={s:sum(not lo<=d[s][t]<=hi for t,(lo,hi) in iv[s].items()) for s in SIDES}
  tb=not total["lower"]<=mass<=total["upper"]
  sums=tuple(sum(d[s][t] for t in ts) for _,s,ts,_,_ in rules)
  flags=tuple(lo<=n<=hi for n,(_,_,_,lo,hi) in zip(sums,rules))
  return ex,inter,tb,sums,flags
 # Full original bounded grouped domain independently reconstructed.
 width=math.prod(hi-lo+1 for lo,hi in ranges.values());require(width<=256)
 hist=Counter();masks=Counter();base_set=set();accepted_set=set();seen=0
 for v in itertools.product(*(range(ranges[k][0],ranges[k][1]+1) for k in keys)):
  seen+=1;_,i,t,sums,flags=evaluate(v)
  if t or any(i.values()):continue
  base_set.add(v);hist[sums]+=1;masks[flags]+=1
  if all(flags):accepted_set.add(v)
 require(seen==width and len(base_set)==a["base_joint_vector_count"] and len(accepted_set)==a["joint_accepted_vector_count"])
 require(a["joint_spectrum"]==[dict(group_sums=list(v),vector_count=n,accepted=all(lo<=z<=hi for z,(_,_,_,lo,hi) in zip(v,rules))) for v,n in sorted(hist.items())])
 require(a["constraint_mask_counts"]==[dict(satisfied=list(f),vector_count=n) for f,n in sorted(masks.items())])
 reports=[]
 for i,(name,s,ts,lo,hi) in enumerate(rules):
  co=Counter()
  for v,n in hist.items():co[v[i]]+=n
  good=sum(n for v,n in co.items() if lo<=v<=hi)
  reports.append(dict(name=name,side=s,categories=[tag(t) for t in ts],lower=lo,upper=hi,accepted_vector_count=good,rejected_vector_count=len(base_set)-good,attainable_group_sum_counts=[dict(group_sum=v,vector_count=n) for v,n in sorted(co.items())]))
 require(reports==a["constraints"])
 status="base_infeasible" if not base_set else "constraints_infeasible" if not accepted_set else "constraints_feasible"
 require(status==a["classification"])
 raw=req["proposal"];require(type(raw) is list and len(raw)==len(keys))
 proposed={}
 for r in raw:
  exact(r,("category","count"));k=ident(r["category"]);n=r["count"]
  require(k in ranges and k not in proposed and type(n) is int and 0<=n<=MAX);proposed[k]=n
 require(set(proposed)==set(keys));v=tuple(proposed[k] for k in keys)
 bound_count=sum(not ranges[k][0]<=n<=ranges[k][1] for k,n in zip(keys,v))
 ex,inter,tb,_,flags=evaluate(v);group_count=sum(not x for x in flags)
 exact_member=not bound_count and not any(ex.values());inter_member=not bound_count and not tb and not any(inter.values())
 grouped_member=inter_member and all(flags)
 require(inter_member==(v in base_set) and grouped_member==(v in accepted_set))
 require(not exact_member or inter_member)
 out=dict(schema="pocket.lattice.l08.explicit_mass_membership.v1",scope="Verify one complete explicitly caller-supplied synthetic typed vector against actual grouped interval domain; no inferred mass or assignment choice.",
   input_sha256=sha(req),grouped_receipt_sha256=req["grouped_receipt_sha256"],candidate_vector_count=width,base_joint_vector_count=len(base_set),joint_accepted_vector_count=len(accepted_set),domain_classification=status,
   source_bound_violation_count=bound_count,shared_total_interval_violated=tb,original_target_mismatch_counts=ex,target_interval_violation_counts=inter,group_constraint_violation_count=group_count,
   joint_exact_member=bool(exact_member),joint_interval_member=bool(inter_member),grouped_member=bool(grouped_member),
   actual_source_mass_inferred=False,assignment_selected=False,mapping_inferred=False,automatic_relaxation_performed=False,raw_proposal_disclosed=False)
 require(len(canon(out))+1<=MAX_OUTPUT);return out
def main():
 try:
  require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
  q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=A.unique,parse_int=A.integer,parse_float=A.real,parse_constant=A.no)
  sys.stdout.buffer.write(canon(audit(q))+b"\n");return 0
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):
  print('{"error":"INVALID_EXPLICIT_MASS_MEMBERSHIP"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
