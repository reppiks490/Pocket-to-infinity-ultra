"""Compare exact supplied ambiguity candidate identity edges, never resolve."""
import hashlib,json,sys
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ("portable_lattice/l07/ambiguity-explanation/ambiguity_explanation.py",11784,"d70307b9cc056630f7afb2a36a44b32c8ce8033e9b81b46451f2fa7ea29e85da"),
 ("portable_lattice/l07/chain-impact/chain_impact.py",7117,"07eb97729b050832c32677e13e8b6a6aac6b406530908b456ceb2811119dd3f4"),
 ("portable_lattice/l07/typed-chain/typed_chain.py",5222,"5a426c804f5c880bb1639dd5dc4667d3ddfb4229676ce3d33a21a14fadc4ecc9"),
 ("portable_lattice/l07/foreign_key_audit.py",5004,"38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17"),
)
MAX_INPUT=1024*1024
MAX_OUTPUT=4*1024*1024
def require(ok):
 if not ok:raise ValueError("invalid_candidate_delta")
def _pins():
 saved=[]
 for rel,n,sha in PINS:
  p=ROOT/rel
  require(not p.is_symlink())
  with p.open("rb") as f:b=f.read(n+1)
  require(len(b)==n and hashlib.sha256(b).hexdigest()==sha)
  saved.append((p,b))
 return saved
def _load():
 p,b=_pins()[0]
 m=ModuleType("_lattice_l07_v3_d_reviewed_C");m.__file__=str(p)
 exec(compile(b,str(p),"exec",dont_inherit=True),m.__dict__)
 return m
try:C=_load()
except (ValueError,OSError,ImportError,SyntaxError):
 if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
 raise
def _digest(v):return C.sha(v)
def _delta(before,after,encode):
 retained=before&after;added=after-before;removed=before-after
 require(len(before)==len(retained)+len(removed) and len(after)==len(retained)+len(added))
 def entries(values):return sorted((encode(x) for x in values),key=C.canon)
 return dict(counts=dict(before=len(before),after=len(after),retained=len(retained),added=len(added),removed=len(removed)),
             retained=entries(retained),added=entries(added),removed=entries(removed))
def _edge(e):return dict(bridge_identity_sha256=_digest(e[0]),terminal_identity_sha256=_digest(e[1]))
def _side(detail,bridge_ids,terminal_ids):
 if detail is None:return None,["first_hop_not_ambiguous"]
 require(detail["actual_bridge_status"]=="ambiguous" and detail["actual_terminal_status"]=="blocked_upstream")
 require(detail["actual_bridge_index"] is None and detail["actual_terminal_parent_index"] is None)
 reasons=set();bset=set();tset=set();edges=set()
 paths=detail["candidate_bridge_paths"]
 require(len(paths)==detail["candidate_bridge_count"])
 for path in paths:
  j=path["candidate_bridge_index"];bs,bk=bridge_ids[j]
  require(bs==path["bridge_identity_status"] and (None if bk is None else _digest(bk))==path["bridge_identity_sha256"])
  if bs!="valid":reasons.add("bridge_identity_"+bs)
  else:bset.add(bk)
  candidates=path["terminal_candidates"]
  require(len(candidates)==path["terminal_candidate_count"])
  if not candidates:reasons.add("terminal_path_"+path["terminal_hop_status"])
  for term in candidates:
   t=term["candidate_terminal_parent_index"];ts,tk=terminal_ids[t]
   require(ts==term["terminal_identity_status"] and (None if tk is None else _digest(tk))==term["terminal_identity_sha256"])
   if ts!="valid":reasons.add("terminal_identity_"+ts)
   else:
    tset.add(tk)
    if bs=="valid":edges.add((bk,tk))
 if reasons:return None,sorted(reasons)
 require(len(bset)==detail["candidate_bridge_count"] and len(edges)==detail["terminal_candidate_incidence_count"])
 require(len(tset)==detail["distinct_complete_terminal_identity_count"])
 return (bset,tset,edges),[]
def audit(req):
 _pins()
 require(type(req) is dict and set(req)=={"explanation","explanation_sha256"})
 require(len(C.canon(req))<=MAX_INPUT)
 pin=req["explanation_sha256"];require(type(pin) is str and len(pin)==64 and all(x in "0123456789abcdef" for x in pin))
 supplied=req["explanation"];report=C.audit(supplied);require(_digest(report)==pin)
 impact=supplied["impact"];declared_bridge=supplied["bridge_identity_keys"];declared_terminal=impact["terminal_identity_keys"]
 details={};identities={}
 for side in ("before","after"):
  s=report["snapshots"][side];details[side]={x["child_index"]:x for x in s["ambiguous_children"]}
  snap=impact[side];identities[side]=(C._identity(snap["bridges"],declared_bridge),C._identity(snap["parents"],declared_terminal))
 child_ids=C._identity(impact["children"],impact["child_identity_keys"])
 indices=sorted(set(details["before"])|set(details["after"]))
 children=[]
 for i in indices:
  status,identity=child_ids[i];require(status=="valid")
  child_sha=_digest(identity);source={side:details[side].get(i) for side in ("before","after")}
  outcomes={}
  for side,d in source.items():
   if d is not None:require(d["child_identity_sha256"]==child_sha)
   outcomes[side]=_side(d,*identities[side])
  before,br=outcomes["before"];after,ar=outcomes["after"];compare=not br and not ar
  result=dict(child_index=i,child_identity_sha256=child_sha,
    comparison="compared" if compare else "withheld",
    before_class=source["before"]["classification"] if source["before"] else None,
    after_class=source["after"]["classification"] if source["after"] else None,
    before_actual_status="blocked_upstream" if source["before"] else "outside_ambiguous_candidate_scope",
    after_actual_status="blocked_upstream" if source["after"] else "outside_ambiguous_candidate_scope",
    before_withhold_reasons=br,after_withhold_reasons=ar,
    bridges=None,terminals=None,edges=None)
  if compare:
   result.update(bridges=_delta(before[0],after[0],_digest),terminals=_delta(before[1],after[1],_digest),edges=_delta(before[2],after[2],_edge))
  children.append(result)
 compared=sum(x["comparison"]=="compared" for x in children)
 result=dict(schema="pocket.lattice.l07.candidate_delta.v1",
  scope="Declared candidate identity incidence delta, not selected paths or actual terminal reachability.",
  input_sha256=_digest(req),explanation_sha256=pin,impact_sha256=report["impact_sha256"],
  before_chain_receipt_sha256=report["snapshots"]["before"]["chain_receipt_sha256"],
  after_chain_receipt_sha256=report["snapshots"]["after"]["chain_receipt_sha256"],
  child_count=report["child_count"],candidate_scope_count=len(children),outside_candidate_scope_count=report["child_count"]-len(children),
  compared_count=compared,withheld_count=len(children)-compared,children=children,
  actual_resolution_performed=False,actual_join_performed=False,actual_mutation_performed=False,identity_inferred=False,external_source_verified=False)
 require(len(C.canon(result))<=MAX_OUTPUT)
 return result
def main():
 try:
  require(not sys.argv[1:])
  raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
  fk=C.B.fk;req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=fk._object,parse_int=fk._int,parse_float=fk._float,parse_constant=fk._constant)
  sys.stdout.buffer.write(C.canon(audit(req))+b"\n");return 0
 except (ValueError,TypeError,KeyError,RecursionError,OverflowError,OSError):
  print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
