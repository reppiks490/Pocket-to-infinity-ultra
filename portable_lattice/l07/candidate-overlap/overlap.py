"""Compare two explicit child ambiguity candidate sets, never selected matches."""
import hashlib,json,sys
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ("portable_lattice/l07/candidate-delta/candidate_delta.py",7052,"4d487bd43f97730f8c8897f782d61a948512691d6f27b32da0d5e2f3436bf6e9"),
 ("portable_lattice/l07/ambiguity-explanation/ambiguity_explanation.py",11784,"d70307b9cc056630f7afb2a36a44b32c8ce8033e9b81b46451f2fa7ea29e85da"),
 ("portable_lattice/l07/chain-impact/chain_impact.py",7117,"07eb97729b050832c32677e13e8b6a6aac6b406530908b456ceb2811119dd3f4"),
 ("portable_lattice/l07/typed-chain/typed_chain.py",5222,"5a426c804f5c880bb1639dd5dc4667d3ddfb4229676ce3d33a21a14fadc4ecc9"),
 ("portable_lattice/l07/foreign_key_audit.py",5004,"38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17"),
)
MAX_INPUT=1024*1024
MAX_OUTPUT=4*1024*1024
MAX_PAIRS=8
SIDES=("before","after")
def require(ok):
 if not ok:raise ValueError("invalid_candidate_overlap")
def _pins():
 saved=[]
 for rel,n,h in PINS:
  p=ROOT/rel;require(not p.is_symlink())
  with p.open("rb") as f:b=f.read(n+1)
  require(len(b)==n and hashlib.sha256(b).hexdigest()==h);saved.append((p,b))
 return saved
def _load():
 p,b=_pins()[0];m=ModuleType("_lattice_l07_v3_e_reviewed_D");m.__file__=str(p)
 exec(compile(b,str(p),"exec",dont_inherit=True),m.__dict__);return m
try:D=_load()
except (ValueError,OSError,ImportError,SyntaxError):
 if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
 raise
C=D.C
def _is_digest(v):return type(v) is str and len(v)==64 and all(c in "0123456789abcdef" for c in v)
def _overlap(left,right,encode):
 shared=left&right;l=left-right;r=right-left;union=left|right
 require(len(left)==len(l)+len(shared) and len(right)==len(r)+len(shared) and len(union)==len(l)+len(r)+len(shared))
 def witness(s):return sorted((encode(x) for x in s),key=C.canon)
 return dict(counts=dict(left=len(left),right=len(right),shared=len(shared),left_only=len(l),right_only=len(r),union=len(union)),
             shared=witness(shared),left_only=witness(l),right_only=witness(r))
def _verify_set(values,receipt,side,encode):
 # Actual D's exact retained + per-side removed/added receipt must agree
 # with reconstructed full typed candidate set; no digest-only intersection.
 require(len(values)==receipt["counts"][side])
 removed_or_added="removed" if side=="before" else "added"
 want=sorted(receipt["retained"]+receipt[removed_or_added],key=C.canon)
 require(sorted((encode(x) for x in values),key=C.canon)==want)
def audit(req):
 _pins();require(type(req) is dict and set(req)=={"delta","delta_sha256","pairs"})
 require(len(C.canon(req))<=MAX_INPUT and _is_digest(req["delta_sha256"]))
 dreq=req["delta"];dr=D.audit(dreq);require(C.sha(dr)==req["delta_sha256"])
 er=dreq["explanation"];cr=C.audit(er);require(C.sha(cr)==dr["explanation_sha256"])
 require(cr["impact_sha256"]==dr["impact_sha256"])
 impact=er["impact"];child_ids=C._identity(impact["children"],impact["child_identity_keys"])
 index={}
 for i,(status,k) in enumerate(child_ids):
  require(status=="valid");h=C.sha(k);require(h not in index);index[h]=i
 raw=req["pairs"];require(type(raw) is list and 1<=len(raw)<=MAX_PAIRS)
 pairs=set()
 for q in raw:
  require(type(q) is list and len(q)==2 and all(_is_digest(h) and h in index for h in q) and q[0]!=q[1])
  p=tuple(sorted(q));require(p not in pairs);pairs.add(p)
 drows={x["child_index"]:x for x in dr["children"]}
 crows={side:{x["child_index"]:x for x in cr["snapshots"][side]["ambiguous_children"]} for side in SIDES}
 identities={side:(C._identity(impact[side]["bridges"],er["bridge_identity_keys"]),C._identity(impact[side]["parents"],impact["terminal_identity_keys"])) for side in SIDES}
 memo={}
 def qualified(h):
  i=index[h];row=drows.get(i)
  if row is None:return None,["outside_candidate_scope"]
  require(row["child_identity_sha256"]==h)
  if row["comparison"]!="compared":
   return None,sorted(set(row["before_withhold_reasons"]+row["after_withhold_reasons"])) or ["not_qualified"]
  sets={}
  for side in SIDES:
   detail=crows[side][i];require(detail["child_identity_sha256"]==h)
   values,reasons=D._side(detail,*identities[side]);require(not reasons and values is not None)
   for vs,k,enc in zip(values,("bridges","terminals","edges"),(C.sha,C.sha,D._edge)):_verify_set(vs,row[k],side,enc)
   sets[side]=values
  return sets,[]
 out=[]
 for left,right in sorted(pairs):
  for h in (left,right):
   if h not in memo:memo[h]=qualified(h)
  ls,lr=memo[left];rs,rr=memo[right];compare=ls is not None and rs is not None
  row=dict(left_child_identity_sha256=left,right_child_identity_sha256=right,
    comparison="compared" if compare else "withheld",left_withhold_reasons=lr,right_withhold_reasons=rr,
    before=None,after=None,bridge_shared_count_delta=None,terminal_shared_count_delta=None,edge_shared_count_delta=None)
  if compare:
   for side in SIDES:
    c={k:_overlap(a,b,enc) for k,a,b,enc in zip(("bridges","terminals","edges"),ls[side],rs[side],(C.sha,C.sha,D._edge))}
    c.update(left_actual_terminal_status="blocked_upstream",right_actual_terminal_status="blocked_upstream")
    row[side]=c
   for k,name in (("bridges","bridge"),("terminals","terminal"),("edges","edge")):row[name+"_shared_count_delta"]=row["after"][k]["counts"]["shared"]-row["before"][k]["counts"]["shared"]
  out.append(row)
 result=dict(schema="pocket.lattice.l07.candidate_overlap.v1",
  scope="Shared declared candidate identities and path incidences of nominated children; not selected match or causal relationship.",
  input_sha256=C.sha(req),delta_sha256=req["delta_sha256"],explanation_sha256=dr["explanation_sha256"],impact_sha256=dr["impact_sha256"],
  child_count=dr["child_count"],pair_count=len(out),compared_count=sum(x["comparison"]=="compared" for x in out),withheld_count=sum(x["comparison"]=="withheld" for x in out),pairs=out,
  actual_resolution_performed=False,actual_join_performed=False,actual_mutation_performed=False,identity_inferred=False,external_source_verified=False)
 require(len(C.canon(result))<=MAX_OUTPUT);return result
def main():
 try:
  require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
  fk=C.B.fk;req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=fk._object,parse_int=fk._int,parse_float=fk._float,parse_constant=fk._constant)
  sys.stdout.buffer.write(C.canon(audit(req))+b"\n");return 0
 except (ValueError,TypeError,KeyError,RecursionError,OverflowError,OSError,UnicodeError):
  print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
