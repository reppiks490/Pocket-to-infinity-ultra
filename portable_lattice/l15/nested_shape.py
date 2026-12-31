"""Lattice L15 — exact typed-path JSON shape comparison."""
import json
import math
import sys
from collections import Counter

MAX_BYTES=1_048_576
MAX_PATH_BYTES=1_048_576
MAX_DEPTH=24
MAX_NODES=20_000
MAX_PATHS=4_096
MAX_DOCUMENTS=1_000
MAX_OBJECT_FIELDS=128
MAX_ARRAY_ITEMS=1_000
MAX_KEY_BYTES=128
MAX_TEXT_BYTES=4_096
MAX_INTEGER=(1<<53)-1
EMPTY="uncomparable_empty_dataset"


class InputError(ValueError):
    """A static validation error; no input value is echoed."""


def _text(value,limit,label):
    if type(value) is not str:
        raise InputError(label+" must be text")
    if len(value)>limit:
        raise InputError(label+" exceeds UTF-8 byte limit")
    try:
        size=len(value.encode("utf-8","strict"))
    except UnicodeError:
        raise InputError(label+" contains invalid Unicode") from None
    if size>limit:
        raise InputError(label+" exceeds UTF-8 byte limit")
    return size


def _segments(path):
    return [{tag:value} for tag,value in path]


def _kind(value):
    t=type(value)
    if value is None:
        return "null"
    if t is bool:
        return "boolean"
    if t is int:
        if abs(value)>MAX_INTEGER:
            raise InputError("integer exceeds portable exact range")
        return "integer"
    if t is float:
        if not math.isfinite(value):
            raise InputError("number must be finite")
        return "real"
    if t is str:
        return "string"
    if t is list:
        if len(value)>MAX_ARRAY_ITEMS:
            raise InputError("array exceeds item limit")
        return "array"
    if t is dict:
        if len(value)>MAX_OBJECT_FIELDS:
            raise InputError("object exceeds field limit")
        return "object"
    raise InputError("unsupported non-JSON value")


def _budget_payload(budget,n):
    budget["payload_bytes"]+=n
    if budget["payload_bytes"]>MAX_BYTES:
        raise InputError("combined UTF-8 key and string payload exceeds limit")


def _path_budget(budget,path):
    if path in budget["paths"]:
        return
    budget["paths"].add(path)
    if len(budget["paths"])>MAX_PATHS:
        raise InputError("combined distinct path limit exceeded")
    budget["path_bytes"]+=len(json.dumps(_segments(path),ensure_ascii=False,
                                        separators=(",",":")).encode("utf-8"))
    if budget["path_bytes"]>MAX_PATH_BYTES:
        raise InputError("combined distinct path bytes exceed limit")


def _walk(value,path,counts,budget):
    if len(path)>MAX_DEPTH:
        raise InputError("maximum JSON shape depth exceeded")
    budget["nodes"]+=1
    if budget["nodes"]>MAX_NODES:
        raise InputError("combined node limit exceeded")
    _path_budget(budget,path)
    kind=_kind(value)
    if kind=="string":
        _budget_payload(budget,_text(value,MAX_TEXT_BYTES,"text value"))
    c=counts.setdefault(path,Counter())
    c[kind]+=1
    if kind=="object":
        if not value:
            c["empty_objects"]+=1
        for key,child in value.items():
            _budget_payload(budget,_text(key,MAX_KEY_BYTES,"object key"))
            _walk(child,path+(("key",key),),counts,budget)
    elif kind=="array":
        if not value:
            c["empty_arrays"]+=1
        for i,child in enumerate(value):
            _walk(child,path+(("index",i),),counts,budget)


def _docs(value,mode):
    if mode=="value":
        return [value]
    if type(value) is not list or len(value)>MAX_DOCUMENTS:
        raise InputError("document mode requires an array within document limit")
    return value


def _snapshot(counts,documents):
    types={k:v for k,v in sorted(counts.items()) if k not in {"empty_objects","empty_arrays"}}
    present=sum(types.values())
    return {"present":present,"absent":documents-present,"types":types,
            "empty_objects":counts.get("empty_objects",0),"empty_arrays":counts.get("empty_arrays",0)}


def _rate(bn,bd,an,ad):
    if not bd or not ad:
        return EMPTY
    d=an*bd-bn*ad
    return "increased" if d>0 else "decreased" if d<0 else "unchanged"


def compare(before,after,mode):
    """Report structure at exact typed paths, not scalar values or schema inference."""
    if type(mode) is not str or mode not in {"value","documents"}:
        raise InputError("mode must be value or documents")
    bdocs,adocs=_docs(before,mode),_docs(after,mode)
    bn,an=len(bdocs),len(adocs)
    budget={"nodes":0,"payload_bytes":0,"paths":set(),"path_bytes":0}
    _path_budget(budget,()) # Root stays explicit even for two empty collections.
    b,a={},{}
    for doc in bdocs:
        _walk(doc,(),b,budget)
    bnodes=budget["nodes"]
    for doc in adocs:
        _walk(doc,(),a,budget)
    anodes=budget["nodes"]-bnodes
    result=[]
    comparable=bool(bn and an)
    for path in sorted(budget["paths"]):
        left,right=_snapshot(b.get(path,{}),bn),_snapshot(a.get(path,{}),an)
        bt,at=set(left["types"]),set(right["types"])
        if not comparable:
            presence=EMPTY
        elif not left["present"]:
            presence="introduced"
        elif not right["present"]:
            presence="removed"
        else:
            presence="observed_on_both_sides"
        result.append({"path":_segments(path),"before":left,"after":right,
                       "presence_change":presence,"types_added":sorted(at-bt) if comparable else [],
                       "types_removed":sorted(bt-at) if comparable else [],
                       "absent_rate_change":_rate(left["absent"],bn,right["absent"],an),
                       "null_rate_change":_rate(left["types"].get("null",0),bn,
                                                right["types"].get("null",0),an)})
    return {"schema":"pocket.lattice.l15.nested_json_shape.v1","observation_only":True,
            "mode":mode,"documents_before":bn,"documents_after":an,"nodes_before":bnodes,
            "nodes_after":anodes,"comparison_available":comparable,"paths":result}


def _object(pairs):
    data={}
    for key,value in pairs:
        if key in data:
            raise InputError("duplicate JSON object key")
        data[key]=value
    return data


def _integer(token):
    if len(token)>17:
        raise InputError("integer exceeds portable exact range")
    value=int(token)
    if abs(value)>MAX_INTEGER:
        raise InputError("integer exceeds portable exact range")
    return value


def _real(token):
    value=float(token)
    if not math.isfinite(value):
        raise InputError("number must be finite")
    return value


def _constant(_):
    raise InputError("number must be finite JSON")


def decode(raw):
    if type(raw) is not bytes or len(raw)>MAX_BYTES:
        raise InputError("input exceeds byte limit or is not bytes")
    try:
        data=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_object,
                        parse_int=_integer,parse_float=_real,parse_constant=_constant)
    except InputError:
        raise
    except (ValueError,UnicodeError,RecursionError,OverflowError):
        raise InputError("invalid JSON input") from None
    if type(data) is not dict or set(data)!={"before","after","mode"}:
        raise InputError("input must contain exactly before, after, mode")
    return data["before"],data["after"],data["mode"]


def main():
    try:
        result=compare(*decode(sys.stdin.buffer.read(MAX_BYTES+1)))
        print(json.dumps(result,sort_keys=True,ensure_ascii=True,allow_nan=False))
    except InputError as exc:
        print("L15 input error: "+str(exc),file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
