"""Fixed synthetic typed-chain ambiguity candidate evidence, never resolution."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType

ROOT=Path(__file__).resolve().parents[3]
PINS=(
    ("portable_lattice/l07/chain-impact/chain_impact.py",7117,"07eb97729b050832c32677e13e8b6a6aac6b406530908b456ceb2811119dd3f4"),
    ("portable_lattice/l07/typed-chain/typed_chain.py",5222,"5a426c804f5c880bb1639dd5dc4667d3ddfb4229676ce3d33a21a14fadc4ecc9"),
    ("portable_lattice/l07/foreign_key_audit.py",5004,"38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17"),
)
MAX_INPUT=1024*1024
MAX_OUTPUT=4*1024*1024
MAX_BRIDGE_INCIDENCES=4096
MAX_TERMINAL_INCIDENCES=8192
HOP_STATES=("valid","ambiguous","orphan","absent","null")
IDENTITY_STATES=("valid","ambiguous","absent","null")
CLASSES=("convergent_unique","divergent_unique","unresolved_path_or_identity")
def require(ok):
    if not ok:raise ValueError("invalid_ambiguity_explanation")
def rawsha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
def sha(v):return rawsha(canon(v))
def _read_pins():
    saved=[]
    try:
        for path,size,digest in PINS:
            p=ROOT/path
            if p.is_symlink():raise ValueError("pinned_dependency_mismatch")
            with p.open("rb") as f:b=f.read(size+1)
            require(len(b)==size and rawsha(b)==digest)
            saved.append((p,b))
    except OSError:raise ValueError("pinned_dependency_mismatch") from None
    return saved
def _load():
    # Full literal closure verified before activating held reviewed B bytes.
    # Its own reviewed A/FK loaders validate and compile exact fixed sources.
    p,b=_read_pins()[0]
    m=ModuleType("_lattice_l07_v3_c_reviewed_B");m.__file__=str(p)
    exec(compile(b,str(p),"exec",dont_inherit=True),m.__dict__)
    return m
try:B=_load()
except (ValueError,OSError,ImportError,SyntaxError):
    if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
    raise

def _typed(value):
    # Independent exact tags equivalent to original FK on its already
    # validated scalar domain; no bool↔int or integer↔float coercion.
    t=type(value)
    if t is bool:return ("bool",value)
    if t is int:return ("int",value)
    if t is float:return ("float",value.hex())
    if t is str:return ("string",value)
    if t is type(None):return ("null",)
    raise ValueError("invalid_scalar")
def _key(row,fields):
    if any(k not in row for k in fields):return "absent",None
    if any(row[k] is None for k in fields):return "null",None
    return "complete",tuple(_typed(row[k]) for k in fields)
def _index(rows,fields):
    ix=defaultdict(list)
    for i,r in enumerate(rows):
        s,k=_key(r,fields)
        if s=="complete":ix[k].append(i)
    return ix
def _identity(rows,fields):
    keys=[_key(r,fields) for r in rows]
    counts=Counter(k for s,k in keys if s=="complete")
    result=[]
    for s,k in keys:
        if s=="complete":s="valid" if counts[k]==1 else "ambiguous"
        result.append((s,k))
    return result
def _lookup(row,fields,index):
    s,k=_key(row,fields)
    if s!="complete":return s,[]
    found=index.get(k,[])
    return ("orphan" if not found else "valid" if len(found)==1 else "ambiguous"),found
def _receipt_matches(ledger,i,status,indices):
    """Reconcile independent exact ordinal candidates with actual A groups."""
    row=ledger["children"][i]
    require(row["index"]==i and row["status"]==status)
    if status=="ambiguous":
        groups=[g["parent_indices"] for g in ledger["duplicate_parent_groups"] if g["group_id"]==row["group_id"]]
        require(groups==[indices] and len(indices)>1 and "parent_index" not in row)
    elif status=="valid":
        require(indices==[row["parent_index"]] and "group_id" not in row)
    else:require(not indices and "parent_index" not in row and "group_id" not in row)

def _one_side(impact,side,bridge_identity_keys,result_B,work):
    children=impact["children"];snap=impact[side];bridges=snap["bridges"];parents=snap["parents"]
    shared={k:impact[k] for k in ("child_keys","bridge_keys","bridge_parent_keys","parent_keys")}
    # Actual A independently recomputed; compare exact B's recorded underlying
    # receipts before examining candidate evidence. No untrusted report input.
    report=B.chain.audit(dict(children=children,bridges=bridges,parents=parents,**shared))
    h=sha(report)
    require(h==result_B[side+"_chain_receipt_sha256"] and report["counts"]==result_B[side+"_chain_counts"])
    br_index=_index(bridges,shared["bridge_keys"]);p_index=_index(parents,shared["parent_keys"])
    b_ids=_identity(bridges,bridge_identity_keys);p_ids=_identity(parents,impact["terminal_identity_keys"])
    c_ids=_identity(children,impact["child_identity_keys"])
    bridge_hops=[]
    for j,br in enumerate(bridges):
        s,indices=_lookup(br,shared["bridge_parent_keys"],p_index)
        _receipt_matches(report["hop_bridge_parent"],j,s,indices);bridge_hops.append((s,indices))
    details=[];classes=Counter()
    for i,ch in enumerate(children):
        state,bindices=_lookup(ch,shared["child_keys"],br_index)
        _receipt_matches(report["hop_child_bridge"],i,state,bindices)
        actual=report["child_traces"][i]
        b_actual=result_B["children"][i]
        require(b_actual["child_index"]==i and c_ids[i][0]=="valid" and b_actual["child_identity_sha256"]==sha(c_ids[i][1]))
        require(actual["child_index"]==i and all(actual[k]==b_actual[side][k] for k in ("bridge_status","bridge_index","terminal_status","terminal_parent_index")))
        if state!="ambiguous":continue
        # Original A/B status always remains blocked. Candidate evidence is
        # not an actual path or identity selection, even if it converges.
        require(actual["terminal_status"]=="blocked_upstream" and actual["bridge_index"] is None and actual["terminal_parent_index"] is None)
        require(b_actual[side]["terminal_identity_status"]=="unavailable" and b_actual[side]["terminal_identity_sha256"] is None and b_actual[side]["reached_terminal_row_sha256"] is None)
        work["bridge_candidate_incidences"]+=len(bindices)
        work["terminal_candidate_incidences"]+=sum(len(bridge_hops[j][1]) for j in bindices)
        require(work["bridge_candidate_incidences"]<=MAX_BRIDGE_INCIDENCES and work["terminal_candidate_incidences"]<=MAX_TERMINAL_INCIDENCES)
        paths=[];hop_counts=Counter();terminal_counts=Counter();known=set()
        all_paths_have=True;all_complete=True;all_unique=True
        for j in bindices:
            br_status,br_key=b_ids[j];status,indices=bridge_hops[j]
            hop_counts[status]+=1;all_paths_have&=bool(indices);all_unique&=status=="valid"
            candidates=[]
            for t in indices:
                id_status,id_key=p_ids[t];terminal_counts[id_status]+=1
                all_complete&=id_key is not None;all_unique&=id_status=="valid"
                if id_key is not None:known.add(id_key)
                candidates.append(dict(candidate_terminal_parent_index=t,terminal_identity_status=id_status,
                                       terminal_identity_sha256=sha(id_key) if id_key is not None else None))
            paths.append(dict(candidate_bridge_index=j,bridge_identity_status=br_status,
                              bridge_identity_sha256=sha(br_key) if br_key is not None else None,
                              terminal_hop_status=status,terminal_candidate_count=len(candidates),terminal_candidates=candidates))
        classification=("convergent_unique" if len(known)==1 else "divergent_unique") if all_unique else "unresolved_path_or_identity"
        require(not all_unique or len(known)>=1)
        classes[classification]+=1
        require(sum(hop_counts.values())==len(paths)==len(bindices))
        require(sum(terminal_counts.values())==sum(x["terminal_candidate_count"] for x in paths))
        details.append(dict(child_index=i,child_identity_sha256=b_actual["child_identity_sha256"],actual_bridge_status="ambiguous",actual_bridge_index=None,
                            actual_terminal_status="blocked_upstream",actual_terminal_parent_index=None,actual_terminal_identity_status="unavailable",
                            classification=classification,all_paths_have_candidates=all_paths_have,
                            all_candidate_rows_same_complete_identity=bool(all_paths_have and all_complete and len(known)==1),
                            distinct_complete_terminal_identity_count=len(known),candidate_bridge_count=len(paths),
                            terminal_candidate_incidence_count=sum(terminal_counts.values()),
                            terminal_hop_status_counts={k:hop_counts[k] for k in HOP_STATES},
                            candidate_terminal_identity_status_counts={k:terminal_counts[k] for k in IDENTITY_STATES},candidate_bridge_paths=paths))
    require(len(details)==report["hop_child_bridge"]["counts"]["children"]["ambiguous"]==sum(classes.values()))
    return dict(chain_receipt_sha256=h,actual_chain_counts=report["counts"],
                ambiguous_child_count=len(details),classification_counts={k:classes[k] for k in CLASSES},ambiguous_children=details)

def audit(req):
    _read_pins()
    require(type(req) is dict and set(req)=={"impact","impact_sha256","bridge_identity_keys"})
    require(len(canon(req))<=MAX_INPUT)
    digest=req["impact_sha256"]
    require(type(digest) is str and len(digest)==64 and all(c in "0123456789abcdef" for c in digest))
    keys=B.fk._keys(req["bridge_identity_keys"])
    impact=req["impact"]
    # Actual B validates all supplied before/after rows and ordered keys,
    # explicit complete unique child IDs and terminal ID field declarations.
    report_B=B.audit(impact)
    require(sha(report_B)==digest)
    work=dict(bridge_candidate_incidences=0,terminal_candidate_incidences=0)
    snapshots={side:_one_side(impact,side,keys,report_B,work) for side in ("before","after")}
    all_details=[c for side in snapshots.values() for c in side["ambiguous_children"]]
    require(work["bridge_candidate_incidences"]==sum(c["candidate_bridge_count"] for c in all_details))
    require(work["terminal_candidate_incidences"]==sum(c["terminal_candidate_incidence_count"] for c in all_details))
    result=dict(schema="pocket.lattice.l07.ambiguity_explanation.v1",
                scope="Exact supplied ambiguity candidates only; unchanged blocked actual chain status, no resolution or joined payload.",
                input_sha256=sha(req),impact_sha256=digest,bridge_identity_keys_sha256=sha(keys),
                child_count=report_B["child_count"],snapshots=snapshots,
                work=dict(work,bridge_candidate_limit=MAX_BRIDGE_INCIDENCES,terminal_candidate_limit=MAX_TERMINAL_INCIDENCES),
                actual_resolution_performed=False,actual_join_performed=False,actual_mutation_performed=False,
                identity_inferred=False,external_source_verified=False)
    require(len(canon(result))<=MAX_OUTPUT)
    return result

def main():
    try:
        require(not sys.argv[1:])
        raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        request=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=B.fk._object,
            parse_int=B.fk._int,parse_float=B.fk._float,parse_constant=B.fk._constant)
        sys.stdout.buffer.write(canon(audit(request))+b"\n");return 0
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError,OSError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
