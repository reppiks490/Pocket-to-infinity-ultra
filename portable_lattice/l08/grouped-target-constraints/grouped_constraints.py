"""Bounded grouped target reporting constraints over one exact G joint interval domain."""
import hashlib,itertools,json,math,os,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ("portable_lattice/l08/crosswalk.py",6323,"c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee"),
 ("portable_lattice/l08/common-mass/common_mass.py",8339,"721b6ff4fb3832d0e6e8e8e6d3fba18dc77ace8814144a451e657000fc50451f"),
 ("portable_lattice/l08/reverse-mass-bounds/reverse_mass_bounds.py",7688,"0385bfdbf03aa3c24993423b1d0f323fda0a81c5553d96aee1ce79eafad622c7"),
 ("portable_lattice/l08/target-interval-reconciliation/interval_reconciliation.py",8107,"803073ddfddcce88c4fd8629c99efe115b4642cc6fdda16b2270184eade14681"),
)
SIDES=("before","after");MAX=(1<<63)-1;WIRE=524288
class PinError(ValueError):pass
def need(v):
 if not v:raise ValueError("INVALID_GROUP_CONSTRAINT")
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=620);return int(s)
def real(s):need(len(s)<=620);v=float(s);need(math.isfinite(v));return v
def no(_):raise ValueError("INVALID_GROUP_CONSTRAINT")
def identity(v):
 t={bool:"boolean",int:"integer",float:"real",str:"string"}.get(type(v));need(t is not None)
 if t=="real":need(math.isfinite(v) and not(v==0 and math.copysign(1,v)<0))
 if t=="integer":need(v.bit_length()<=2048)
 if t=="string":need(len(v.encode("utf-8","strict"))<=512)
 return t,v
def tag(k):return dict(type=k[0],value=str(k[1]) if k[0]=="integer" else k[1])
def bounds(v):return None if not v else dict(min=min(v),max=max(v))
def limit(x):need(type(x) is int and 0<=x<=6*MAX);return x
def actual(q,digest):
 need(type(digest) is str and re.fullmatch("[0-9a-f]{64}",digest) is not None)
 held=[]
 for rel,size,h in PINS:
  p=ROOT/rel
  try:
   if p.is_symlink():raise PinError("DEPENDENCY_MISMATCH")
   with p.open("rb") as f:b=f.read(size+1)
  except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
  if len(b)!=size or sha(b)!=h:raise PinError("DEPENDENCY_MISMATCH")
  held.append((rel,b))
 with tempfile.TemporaryDirectory(prefix="l08-grouped-") as td:
  root=Path(td)
  for rel,b in held:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  p=subprocess.run([sys.executable,"-I","-B",str(root/PINS[-1][0])],input=canon(q),capture_output=True,cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=45)
 need(p.returncode==0 and not p.stderr and len(p.stdout)<=262144)
 r=json.loads(p.stdout);need(p.stdout==canon(r)+b"\n" and sha(canon(r))==digest and r["schema"]=="pocket.lattice.l08.target_interval_reconciliation.v1" and r["request_sha256"]==sha(canon(q)))
 return r
def audit(req):
 need(type(req) is dict and set(req)=={"interval_request","interval_receipt_sha256","constraints"} and len(canon(req))<=WIRE)
 q=req["interval_request"];g=actual(q,req["interval_receipt_sha256"])
 c=q["common_request"];ranges={identity(x["category"]):(x["lower"],x["upper"]) for x in c["source_bounds"]};keys=sorted(ranges)
 targets={s:sorted(identity(x) for x in c[s]["mapping"]["target_vocab"]) for s in SIDES}
 # Reconstruct preimage sets independently instead of using G's internal map loop.
 pre={s:{t:tuple(i for i,k in enumerate(keys) if any(identity(e["source"])==k and identity(e["target"])==t for e in c[s]["mapping"]["edges"])) for t in targets[s]} for s in SIDES}
 intervals={s:{identity(x["category"]):(x["lower"],x["upper"]) for x in q["target_intervals"][s]} for s in SIDES}
 total=q["total_mass_interval"];spec=req["constraints"];need(type(spec) is list and 1<=len(spec)<=4)
 names=set();rules=[]
 for x in spec:
  need(type(x) is dict and set(x)=={"name","side","categories","lower","upper"} and type(x["name"]) is str and re.fullmatch("[A-Za-z0-9_-]{1,64}",x["name"]) is not None and x["name"] not in names)
  names.add(x["name"]);s=x["side"];need(s in SIDES and type(x["categories"]) is list and 1<=len(x["categories"])<=6)
  members=[identity(v) for v in x["categories"]];need(len(set(members))==len(members) and set(members)<=set(targets[s]))
  lo,hi=limit(x["lower"]),limit(x["upper"]);need(lo<=hi);rules.append((x["name"],s,tuple(sorted(members)),lo,hi))
 hist=Counter();accepted=Counter();masks=Counter();seen=0;mass=[];projs={s:[] for s in SIDES};paired=[]
 width=math.prod(hi-lo+1 for lo,hi in ranges.values());need(width<=256)
 for vector in itertools.product(*(range(ranges[k][0],ranges[k][1]+1) for k in keys)):
  seen+=1;vtotal=sum(vector)
  p={s:{t:sum(vector[j] for j in pre[s][t]) for t in targets[s]} for s in SIDES}
  need(all(sum(p[s].values())==vtotal for s in SIDES))
  if not total["lower"]<=vtotal<=total["upper"] or not all(lo<=p[s][t]<=hi for s in SIDES for t,(lo,hi) in intervals[s].items()):continue
  mass.append(vtotal)
  for s in SIDES:projs[s].append(tuple(p[s][t] for t in targets[s]))
  paired.append(tuple(projs[s][-1] for s in SIDES))
  v=tuple(sum(p[s][t] for t in members) for _,s,members,_,_ in rules)
  flags=tuple(lo<=n<=hi for n,(_,_,_,lo,hi) in zip(v,rules));hist[v]+=1;masks[flags]+=1
  if all(flags):accepted[v]+=1
 base=g["domains"]["joint_interval"];need(seen==g["candidate_vector_count"]==width and len(mass)==base["vector_count"]==sum(hist.values())==sum(masks.values()))
 need(bounds(mass)==base["total_mass_bounds"] and len(set(paired))==base["paired_target_tuple_count"])
 for s in SIDES:
  report=base["target_projections"][s];need(report["distinct_target_tuple_count"]==len(set(projs[s])))
  need(report["target_bounds"]==[dict(category=tag(t),attainable=bounds([p[j] for p in projs[s]])) for j,t in enumerate(targets[s])])
 reports=[]
 for i,(name,s,members,lo,hi) in enumerate(rules):
  count=Counter()
  for v,n in hist.items():count[v[i]]+=n
  good=sum(n for v,n in count.items() if lo<=v<=hi);need(good==sum(n for flags,n in masks.items() if flags[i]))
  reports.append(dict(name=name,side=s,categories=[tag(t) for t in members],lower=lo,upper=hi,accepted_vector_count=good,rejected_vector_count=len(mass)-good,attainable_group_sum_counts=[dict(group_sum=v,vector_count=n) for v,n in sorted(count.items())]))
 result=dict(schema="pocket.lattice.l08.grouped_target_constraints.v1",request_sha256=sha(canon(req)),interval_receipt_sha256=req["interval_receipt_sha256"],base_joint_vector_count=len(mass),joint_accepted_vector_count=sum(accepted.values()),classification="base_infeasible" if not mass else "constraints_infeasible" if not accepted else "constraints_feasible",constraints=reports,joint_spectrum=[dict(group_sums=list(v),vector_count=n,accepted=bool(accepted[v])) for v,n in sorted(hist.items())],constraint_mask_counts=[dict(satisfied=list(f),vector_count=n) for f,n in sorted(masks.items())],actual_source_mass_inferred=False,assignment_selected=False,scope="Exact hypothetical group-sum constraints on one supplied joint reporting interval domain; overlap allowed, no inferred mapping, actual mass, probability, automatic relaxation or recommendation.")
 need(len(canon(result))+1<=262144);return result
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(WIRE+1);need(len(raw)<=WIRE)
  req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no)
  sys.stdout.buffer.write(canon(audit(req))+b"\n");return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):
  print('{"error":"INVALID_GROUP_CONSTRAINT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
