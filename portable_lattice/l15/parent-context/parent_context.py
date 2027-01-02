"""Explicit nested parent-occurrence shape contract; supplied documents only."""
from __future__ import annotations
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType

PINNED_ROOT_SHA256="04ce1ba4d5ec6043aa5c82aa81e2fced4d2171c93873438e58ebe828b9dd125d"
PINNED_ROOT_BYTES=7604

def _load_pinned_root():
    path=Path(__file__).resolve().parent.parent/"nested_shape.py"
    try:
        with path.open("rb") as f:
            reviewed=f.read(PINNED_ROOT_BYTES+1)
    except OSError:
        raise ImportError("pinned_dependency_mismatch") from None
    if len(reviewed)!=PINNED_ROOT_BYTES or hashlib.sha256(reviewed).hexdigest()!=PINNED_ROOT_SHA256:
        raise ImportError("pinned_dependency_mismatch")
    mod=ModuleType("portable_lattice.l15._parent_context_pinned_nested_shape")
    mod.__file__=str(path)
    # Literal reviewed bytes only; no caller-selected module or import lookup.
    exec(compile(reviewed,str(path),"exec"),mod.__dict__)
    return mod

try:
    root=_load_pinned_root()
except ImportError:
    if __name__=="__main__":
        print('{"error":"pinned_dependency_mismatch"}',file=sys.stderr)
        raise SystemExit(2)
    raise

MAX_INPUT_BYTES=root.MAX_BYTES
MAX_OUTPUT_BYTES=4*1024*1024
MAX_TERMINALS=2048
MAX_EXPANSION_STATES=8192
MAX_CONTRACTS=16
MAX_WITNESSES=32
KINDS={"boolean","integer","real","string","array","object"}
FAILURES=("missing_key","index_out_of_range","empty_wildcard","null_intermediate","wrong_kind_intermediate")

class Refused(ValueError):
    pass

def _require(ok):
    if not ok:raise Refused("invalid_parent_context")

def _keys(value,keys):
    _require(type(value) is dict and set(value)==set(keys))

def _canon(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")

def _sha(value):return hashlib.sha256(_canon(value)).hexdigest()

def _key(value):
    root._text(value,root.MAX_KEY_BYTES,"declared key")
    return value

def _path(value):
    _require(type(value) is list and len(value)<=root.MAX_DEPTH)
    out=[]
    for s in value:
        _require(type(s) is dict and len(s)==1)
        if "key" in s:out.append(("key",_key(s["key"])))
        elif "index" in s:
            _require(type(s["index"]) is int and 0<=s["index"]<root.MAX_ARRAY_ITEMS)
            out.append(("index",s["index"]))
        else:
            _require(set(s)=={"any_index"} and s["any_index"] is True)
            out.append(("any_index",True))
    return tuple(out)

def _cardinality(value):
    _keys(value,{"min","max"})
    a,b=value["min"],value["max"]
    _require(type(a) is int and type(b) is int and 0<=a<=b<=root.MAX_ARRAY_ITEMS)
    return (a,b)

def _contract(request):
    kind=request["parent_kind"];_require(type(kind) is str and kind in {"object","array"})
    raw=request["child_contracts"]
    _require(type(raw) is list and len(raw)<=MAX_CONTRACTS)
    contracts={}
    for c in raw:
        _keys(c,{"key","allowed_kind","required","nullable","cardinality"})
        key=_key(c["key"]);_require(key not in contracts)
        _require(type(c["allowed_kind"]) is str and c["allowed_kind"] in KINDS)
        _require(type(c["required"]) is bool and type(c["nullable"]) is bool)
        if c["cardinality"] is not None:
            _require(c["allowed_kind"]=="array");_cardinality(c["cardinality"])
        contracts[key]=c
    pair=request["co_occurrence"]
    if pair is not None:
        _require(type(pair) is list and len(pair)==2 and all(type(k) is str and k in contracts for k in pair) and pair[0]!=pair[1])
    parent_card=request["parent_cardinality"]
    if kind=="object":
        _require(bool(contracts) and parent_card is None)
    else:
        _require(not contracts and parent_card is not None and pair is None)
        _cardinality(parent_card)
    return kind,dict(sorted(contracts.items())),pair,parent_card

def _fraction(n,d):
    return {"numerator":n,"denominator":d} if d else None

def _rate(b,a):
    if b is None or a is None:return None
    diff=a["numerator"]*b["denominator"]-b["numerator"]*a["denominator"]
    return "increased" if diff>0 else "decreased" if diff<0 else "unchanged"

def _child_blank(key):
    return {"key":key,"absent":0,"null":0,"nonnull":0,"required_missing":0,
            "forbidden_null":0,"wrong_kind":0,"cardinality_checked":0,"cardinality_low":0,
            "cardinality_high":0,"conforming":0,"violating":0}

def _match_exact(path,pattern):
    if len(path)!=len(pattern):return False
    for s,(tag,value) in zip(path,pattern):
        if tag=="any_index":
            if set(s)!={"index"}:return False
        elif s!={tag:value}:return False
    return True

def _scan(docs,pattern,kind,contracts,pair,parent_card,root_report,side):
    counts={"documents":len(docs),"documents_with_terminal":0,"documents_without_terminal":0,
            "documents_with_eligible_parent":0,"documents_without_eligible_parent":0,
            "documents_with_parent_violation":0,"terminal_occurrences":0,
            "eligible_parent_occurrences":0,"null_parent_occurrences":0,"wrong_kind_parent_occurrences":0,
            "parents_with_violation":0,"parents_without_violation":0}
    failures={k:0 for k in FAILURES}
    children={k:_child_blank(k) for k in contracts}
    co={"left_key":pair[0],"right_key":pair[1],"both_present":0,"left_only":0,"right_only":0,
        "neither":0,"both_nonnull":0,"both_conforming":0} if pair is not None else None
    card={"checked":0,"below_min":0,"above_max":0,"within":0} if kind=="array" else None
    terminal_types=Counter();states=0;witnesses=[];witness_total=0
    def witness(ordinal,path,code,**extra):
        nonlocal witness_total
        witness_total+=1
        if len(witnesses)<MAX_WITNESSES:
            witnesses.append({"document":ordinal,"path":root._segments(path),"code":code,**extra})
    def walk(value,step,path,ordinal,doc):
        nonlocal states
        states+=1;_require(states<=MAX_EXPANSION_STATES)
        if step<len(pattern):
            tag,arg=pattern[step]
            reason=None
            if value is None:reason="null_intermediate"
            elif tag=="key":
                if type(value) is not dict:reason="wrong_kind_intermediate"
                elif arg not in value:reason="missing_key"
                else:walk(value[arg],step+1,path+(("key",arg),),ordinal,doc)
            elif type(value) is not list:reason="wrong_kind_intermediate"
            elif tag=="index":
                if arg>=len(value):reason="index_out_of_range"
                else:walk(value[arg],step+1,path+(("index",arg),),ordinal,doc)
            elif not value:reason="empty_wildcard"
            else:
                for i,child in enumerate(value):walk(child,step+1,path+(("index",i),),ordinal,doc)
            if reason:
                failures[reason]+=1
                witness(ordinal,path,reason,unreached_step=step)
            return
        counts["terminal_occurrences"]+=1;_require(counts["terminal_occurrences"]<=MAX_TERMINALS)
        doc["terminal"]=True
        actual=root._kind(value);terminal_types[actual]+=1
        if actual=="null":
            counts["null_parent_occurrences"]+=1;witness(ordinal,path,"null_parent");return
        if actual!=kind:
            counts["wrong_kind_parent_occurrences"]+=1;witness(ordinal,path,"wrong_kind_parent");return
        counts["eligible_parent_occurrences"]+=1;doc["eligible"]=True
        violated=False;conforms={}
        if kind=="array":
            card["checked"]+=1;lower,upper=_cardinality(parent_card)
            code="below_min" if len(value)<lower else "above_max" if len(value)>upper else "within"
            card[code]+=1
            if code!="within":
                violated=True;witness(ordinal,path,"parent_cardinality_"+code)
        else:
            for key,c in contracts.items():
                out=children[key];error=None
                if key not in value:
                    out["absent"]+=1
                    if c["required"]:error="required_missing"
                elif value[key] is None:
                    out["null"]+=1
                    if not c["nullable"]:error="forbidden_null"
                else:
                    out["nonnull"]+=1
                    actual_kind=root._kind(value[key])
                    if actual_kind!=c["allowed_kind"]:error="wrong_kind"
                    elif c["cardinality"] is not None:
                        out["cardinality_checked"]+=1
                        a,b=_cardinality(c["cardinality"]);n=len(value[key])
                        if n<a:error="cardinality_low"
                        elif n>b:error="cardinality_high"
                conforms[key]=error is None
                if error:
                    out[error]+=1;out["violating"]+=1;violated=True
                    witness(ordinal,path,error,child_key=key)
                else:out["conforming"]+=1
            if co is not None:
                x,y=pair;xp=x in value;yp=y in value
                co["both_present" if xp and yp else "left_only" if xp else "right_only" if yp else "neither"]+=1
                co["both_nonnull"]+=int(xp and yp and value[x] is not None and value[y] is not None)
                co["both_conforming"]+=int(conforms[x] and conforms[y])
        counts["parents_with_violation" if violated else "parents_without_violation"]+=1
        if violated:doc["violation"]=True
    for ordinal,doc_value in enumerate(docs,1):
        doc={"terminal":False,"eligible":False,"violation":False}
        walk(doc_value,0,(),ordinal,doc)
        for k,column in (("terminal","documents_with_terminal"),("eligible","documents_with_eligible_parent"),("violation","documents_with_parent_violation")):
            counts[column]+=int(doc[k])
    counts["documents_without_terminal"]=len(docs)-counts["documents_with_terminal"]
    counts["documents_without_eligible_parent"]=len(docs)-counts["documents_with_eligible_parent"]
    projected=Counter()
    for row in root_report["paths"]:
        if _match_exact(row["path"],pattern):
            projected.update(row[side]["types"])
    n=counts["eligible_parent_occurrences"]
    checks={"exact_root_terminal_projection":dict(terminal_types)==dict(projected),
            "parent_partition":counts["terminal_occurrences"]==n+counts["null_parent_occurrences"]+counts["wrong_kind_parent_occurrences"],
            "eligible_partition":n==counts["parents_with_violation"]+counts["parents_without_violation"],
            "document_partition":counts["documents_with_terminal"]+counts["documents_without_terminal"]==len(docs)
                and counts["documents_with_eligible_parent"]+counts["documents_without_eligible_parent"]==len(docs)
                and counts["documents_with_parent_violation"]<=counts["documents_with_eligible_parent"]<=counts["documents_with_terminal"],
            "child_partition":all(c["absent"]+c["null"]+c["nonnull"]==n and c["conforming"]+c["violating"]==n
                and c["violating"]==sum(c[k] for k in ("required_missing","forbidden_null","wrong_kind","cardinality_low","cardinality_high"))
                and c["cardinality_low"]+c["cardinality_high"]<=c["cardinality_checked"]<=c["nonnull"] for c in children.values()),
            "cooccurrence_partition":co is None or sum(co[k] for k in ("both_present","left_only","right_only","neither"))==n
                and co["both_nonnull"]<=co["both_present"] and co["both_conforming"]<=n,
            "parent_cardinality_partition":card is None or card["checked"]==n==card["below_min"]+card["above_max"]+card["within"]}
    if not all(checks.values()):raise RuntimeError("parent-context conservation")
    return {"counts":counts,"path_failures":failures,"terminal_types":dict(sorted(terminal_types.items())),
            "children":list(children.values()),"parent_cardinality":card,"co_occurrence":co,
            "parent_violation_fraction":_fraction(counts["parents_with_violation"],n),
            "document_with_eligible_parent_fraction":_fraction(counts["documents_with_eligible_parent"],len(docs)),
            "document_with_parent_violation_fraction":_fraction(counts["documents_with_parent_violation"],len(docs)),
            "witnesses":witnesses,"witness_counts":{"total":witness_total,"shown":len(witnesses),"omitted":witness_total-len(witnesses)},
            "expansion_states":states,"conservation":checks}

def audit(request):
    _keys(request,{"before","after","parent_path","parent_kind","child_contracts","parent_cardinality","co_occurrence"})
    _require(len(_canon(request))<=MAX_INPUT_BYTES)
    path=_path(request["parent_path"])
    kind,contracts,pair,parent_card=_contract(request)
    before,after=request["before"],request["after"]
    # Validate ALL supplied docs (even unselected branches) via exact root.
    original=root.compare(before,after,"documents")
    b=_scan(before,path,kind,contracts,pair,parent_card,original,"before")
    a=_scan(after,path,kind,contracts,pair,parent_card,original,"after")
    result={"schema":"pocket.lattice.l15.parent_context.v1","parent_path":root._segments(path),
            "parent_kind":kind,"child_contracts":list(contracts.values()),"parent_cardinality":parent_card,
            "co_occurrence_keys":pair,"before":b,"after":a,
            "comparison":{"parent_violation_rate_change":_rate(b["parent_violation_fraction"],a["parent_violation_fraction"]),
                          "document_parent_presence_rate_change":_rate(b["document_with_eligible_parent_fraction"],a["document_with_eligible_parent_fraction"])},
            "root_shape_sha256":_sha(original),"canonical_request_sha256":_sha(request),
            "scope":"explicit supplied nested parent occurrence and immediate-child contract only",
            "source_completeness_verified":False,"array_identity_inferred":False,"schema_inferred":False}
    _require(len(_canon(result))+1<=MAX_OUTPUT_BYTES)
    return result

def _real(token):
    _require(len(token)<=512)
    return root._real(token)

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1);_require(len(raw)<=MAX_INPUT_BYTES)
        request=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=root._object,
                           parse_int=root._integer,parse_float=_real,parse_constant=root._constant)
        output=_canon(audit(request))+b"\n"
        _require(len(output)<=MAX_OUTPUT_BYTES)
    except (ValueError,TypeError,RecursionError,OverflowError,KeyError):
        print('{"error":"invalid_parent_context"}',file=sys.stderr)
        return 2
    sys.stdout.buffer.write(output);return 0

if __name__=="__main__":raise SystemExit(main())
