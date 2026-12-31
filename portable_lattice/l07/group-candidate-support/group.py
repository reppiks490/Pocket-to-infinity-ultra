"""Exact group candidate support from actual declared pairwise overlap receipts."""
from collections import Counter,defaultdict
import itertools,hashlib,json,sys
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ("portable_lattice/l07/candidate-overlap/overlap.py",6698,"d8f47ce9f057f16ce54486c3c345c96aeb09e57b89c98ee9ae825237527c9115"),
 ("portable_lattice/l07/candidate-delta/candidate_delta.py",7052,"4d487bd43f97730f8c8897f782d61a948512691d6f27b32da0d5e2f3436bf6e9"),
 ("portable_lattice/l07/ambiguity-explanation/ambiguity_explanation.py",11784,"d70307b9cc056630f7afb2a36a44b32c8ce8033e9b81b46451f2fa7ea29e85da"),
 ("portable_lattice/l07/chain-impact/chain_impact.py",7117,"07eb97729b050832c32677e13e8b6a6aac6b406530908b456ceb2811119dd3f4"),
 ("portable_lattice/l07/typed-chain/typed_chain.py",5222,"5a426c804f5c880bb1639dd5dc4667d3ddfb4229676ce3d33a21a14fadc4ecc9"),
 ("portable_lattice/l07/foreign_key_audit.py",5004,"38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17"),
)
MAX_INPUT=1024*1024
MAX_OUTPUT=4*1024*1024
SIDES=("before","after")
KINDS=("bridges","terminals","edges")
def require(ok):
 if not ok:raise ValueError("invalid_group_candidate_support")
def _pins():
 checked=[]
 for rel,n,h in PINS:
  p=ROOT/rel;require(not p.is_symlink())
  with p.open("rb") as f:b=f.read(n+1)
  require(len(b)==n and hashlib.sha256(b).hexdigest()==h);checked.append((p,b))
 return checked
def _load():
 p,b=_pins()[0];m=ModuleType("_lattice_l07_v3_f_reviewed_E");m.__file__=str(p)
 exec(compile(b,str(p),"exec",dont_inherit=True),m.__dict__);return m
try:E=_load()
except (ValueError,OSError,ImportError,SyntaxError):
 if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
 raise
D=E.D;C=E.C
def _group(sets,encode,group,actual,side,kind):
 # Exact membership masks by full typed set keys; not digest-only comparisons.
 membership={}
 for i,values in enumerate(sets):
  for v in values:membership[v]=membership.get(v,0)|(1<<i)
 buckets=defaultdict(list)
 for v,mask in membership.items():buckets[mask].append(v)
 full=(1<<len(group))-1;counts=Counter(membership.values())
 occupied=[dict(mask=m,count=n,first_witness=min((encode(v) for v in buckets[m]),key=C.canon)) for m,n in sorted(counts.items())]
 subsets=[dict(mask=m,shared_count=sum(n for k,n in counts.items() if k&m==m)) for m in range(1,full+1)]
 by={x["mask"]:x["shared_count"] for x in subsets};hist={str(i):sum(n for k,n in counts.items() if k.bit_count()==i) for i in range(1,len(group)+1)}
 require(sum(counts.values())==len(membership)==sum(hist.values()))
 require(sum(k.bit_count()*n for k,n in counts.items())==sum(len(x) for x in sets))
 require(all(by[1<<i]==len(values) for i,values in enumerate(sets)))
 # Reproject exact full E pairwise witness sets from multi-child masks.
 for i,j in itertools.combinations(range(len(group)),2):
  left,right=1<<i,1<<j
  ep=actual[group[i],group[j]][side][kind]
  categories={"shared":[],"left_only":[],"right_only":[]}
  for v,m in membership.items():
   if m&left and m&right:categories["shared"].append(encode(v))
   elif m&left:categories["left_only"].append(encode(v))
   elif m&right:categories["right_only"].append(encode(v))
  cc={k:len(v) for k,v in categories.items()}
  cc.update(left=len(sets[i]),right=len(sets[j]),union=sum(cc.values()))
  require(cc==ep["counts"] and by[left|right]==cc["shared"])
  require(all(sorted(v,key=C.canon)==ep[k] for k,v in categories.items()))
 pair_all=all(by[(1<<i)|(1<<j)]>0 for i,j in itertools.combinations(range(len(group)),2))
 all_n=by[full];require(not all_n or pair_all)
 return dict(union_count=len(membership),individual_counts=[len(x) for x in sets],occupied_masks=occupied,
  inclusive_subsets=subsets,multiplicity_histogram=hist,all_group_shared=all_n,all_pairs_share_candidate=pair_all,pairwise_but_not_global=pair_all and not all_n)
def audit(req):
 _pins();require(type(req) is dict and set(req)=={"overlap","overlap_sha256","group"})
 require(len(C.canon(req))<=MAX_INPUT and E._is_digest(req["overlap_sha256"]))
 group=req["group"];require(type(group) is list and len(group) in (3,4) and all(E._is_digest(x) for x in group) and len(set(group))==len(group))
 group=sorted(group);ereq=req["overlap"];report=E.audit(ereq);require(C.sha(report)==req["overlap_sha256"])
 actual={(p["left_child_identity_sha256"],p["right_child_identity_sha256"]):p for p in report["pairs"]}
 expected=set(itertools.combinations(group,2));require(set(actual)==expected and len(actual)==report["pair_count"])
 result=dict(schema="pocket.lattice.l07.group_candidate_support.v1",
  scope="Exact higher-order candidate identities and edge incidence membership of explicitly nominated children; pairwise support does not imply a selected shared match.",
  input_sha256=C.sha(req),overlap_sha256=req["overlap_sha256"],delta_sha256=report["delta_sha256"],explanation_sha256=report["explanation_sha256"],impact_sha256=report["impact_sha256"],
  group=group,pair_count=len(expected),comparison="withheld",snapshots=None,all_group_shared_delta=None,withheld_reasons=[],
  actual_resolution_performed=False,actual_join_performed=False,actual_mutation_performed=False,identity_inferred=False,external_source_verified=False)
 reasons=defaultdict(set)
 for (l,r),p in actual.items():
  if p["comparison"]!="compared":
   reasons[l].update(p["left_withhold_reasons"]);reasons[r].update(p["right_withhold_reasons"])
 if any(p["comparison"]!="compared" for p in actual.values()):
  result["withheld_reasons"]=[dict(child_identity_sha256=h,reasons=sorted(v)) for h,v in sorted(reasons.items()) if v]
  require(result["withheld_reasons"]);return result
 # Actual E independently recomputed D/C; rederive qualified complete original
 # candidate sets, binding full actual D/C receipts once more to E.
 dreq=ereq["delta"];dr=D.audit(dreq);require(C.sha(dr)==report["delta_sha256"])
 c_req=dreq["explanation"];cr=C.audit(c_req);require(C.sha(cr)==report["explanation_sha256"] and cr["impact_sha256"]==report["impact_sha256"])
 impact=c_req["impact"];ids={}
 for i,(status,k) in enumerate(C._identity(impact["children"],impact["child_identity_keys"])):
  require(status=="valid");h=C.sha(k);require(h not in ids);ids[h]=i
 require(all(h in ids for h in group));drows={r["child_index"]:r for r in dr["children"]}
 snapshots={}
 for side in SIDES:
  snap=impact[side];identities=(C._identity(snap["bridges"],c_req["bridge_identity_keys"]),C._identity(snap["parents"],impact["terminal_identity_keys"]))
  rows={r["child_index"]:r for r in cr["snapshots"][side]["ambiguous_children"]};values=[]
  for h in group:
   i=ids[h];d=drows[i];require(d["comparison"]=="compared" and d["child_identity_sha256"]==h and rows[i]["child_identity_sha256"]==h)
   sets,reasons=D._side(rows[i],*identities);require(sets is not None and not reasons)
   for vs,kind,enc in zip(sets,KINDS,(C.sha,C.sha,D._edge)):E._verify_set(vs,d[kind],side,enc)
   values.append(sets)
  snapshots[side]={kind:_group([v[i] for v in values],enc,group,actual,side,kind) for i,(kind,enc) in enumerate(zip(KINDS,(C.sha,C.sha,D._edge)))}
  snapshots[side]["actual_terminal_status"]="blocked_upstream_for_all_group_children"
 result.update(comparison="compared",snapshots=snapshots,all_group_shared_delta={k:snapshots["after"][k]["all_group_shared"]-snapshots["before"][k]["all_group_shared"] for k in KINDS})
 require(len(C.canon(result))<=MAX_OUTPUT);return result
def main():
 try:
  require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
  fk=C.B.fk;r=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=fk._object,parse_int=fk._int,parse_float=fk._float,parse_constant=fk._constant)
  sys.stdout.buffer.write(C.canon(audit(r))+b"\n");return 0
 except (ValueError,TypeError,KeyError,RecursionError,OverflowError,OSError,UnicodeError):
  print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
