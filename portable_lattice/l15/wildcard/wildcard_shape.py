"""L15-C: wildcard-array item structure comparison with exact document counts."""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sys

SOURCE_SHA256="04ce1ba4d5ec6043aa5c82aa81e2fced4d2171c93873438e58ebe828b9dd125d"
SOURCE_BYTES=7604
ORIGIN_L20_SHA256="795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f"
MAX_INPUT_BYTES=1_048_576
MAX_OUTPUT_BYTES=4_194_304
MAX_WILDCARD_PATHS=4096
MAX_WILDCARD_PATH_BYTES=1_048_576
MAX_INTEGER=(1<<53)-1
ITEM=("any_index",True)
EMPTY="uncomparable_empty_dataset"
TYPES={type(None):"null",bool:"boolean",int:"integer",float:"real",str:"string",list:"array",dict:"object"}


def stable(value):
    return json.dumps(value,ensure_ascii=True,allow_nan=False,sort_keys=True,
                      separators=(",",":")).encode("ascii")


def verify_source_pin():
    p=Path(__file__).resolve().parents[1]/"nested_shape.py"
    if (not p.is_file() or p.resolve()!=p or p.stat().st_size!=SOURCE_BYTES or
            hashlib.sha256(p.read_bytes()).hexdigest()!=SOURCE_SHA256):
        raise RuntimeError("pinned L15 source mismatch")
    return SOURCE_SHA256


def _require(ok):
    if not ok:raise RuntimeError("positional projection or wildcard invariant failed")


def _segments(path):
    return [{tag:value} for tag,value in path]


def _path_budget(paths,budget,path):
    if path in paths:return
    paths.add(path)
    budget[0]+=len(json.dumps(_segments(path),ensure_ascii=False,separators=(",",":")).encode("utf-8"))
    if len(paths)>MAX_WILDCARD_PATHS or budget[0]>MAX_WILDCARD_PATH_BYTES:
        raise ValueError("wildcard path bound exceeded")


def _blank():
    return {"occurrences":0,"documents_present":0,"documents_with_null":0,"documents_with_nonnull":0,
            "types":Counter(),"empty_objects":0,"empty_arrays":0}


def _walk(value,path,counts,seen,nulls,nonnull,paths,budget):
    _path_budget(paths,budget,path)
    c=counts.setdefault(path,_blank())
    c["occurrences"]+=1
    c["types"][TYPES[type(value)]]+=1
    seen.add(path)
    (nulls if value is None else nonnull).add(path)
    if type(value) is dict:
        if not value:c["empty_objects"]+=1
        for key,child in value.items():
            _walk(child,path+(("key",key),),counts,seen,nulls,nonnull,paths,budget)
    elif type(value) is list:
        if not value:c["empty_arrays"]+=1
        for child in value:
            _walk(child,path+(ITEM,),counts,seen,nulls,nonnull,paths,budget)


def _scan(docs,paths,budget):
    counts={}
    for doc in docs:
        seen,nulls,nonnull=set(),set(),set()
        _walk(doc,(),counts,seen,nulls,nonnull,paths,budget)
        for path in seen:counts[path]["documents_present"]+=1
        for path in nulls:counts[path]["documents_with_null"]+=1
        for path in nonnull:counts[path]["documents_with_nonnull"]+=1
    return counts


def _snapshot(data,docs):
    return {**data,"types":dict(sorted(data["types"].items())),
            "documents_absent":docs-data["documents_present"]}


def _project_path(path):
    result=[]
    for segment in path:
        if set(segment)=={"key"} and type(segment["key"]) is str:
            result.append(("key",segment["key"]))
        elif set(segment)=={"index"} and type(segment["index"]) is int and segment["index"]>=0:
            result.append(ITEM)
        else:raise RuntimeError("unexpected pinned positional path")
    return tuple(result)


def _oracle_projection(original):
    # Positional node counts summed over exact indices should equal wildcard
    # occurrence counts. Document presence cannot be summed because positions
    # may co-occur in one document; our independent document sets handle that.
    result={}
    for record in original["paths"]:
        key=_project_path(record["path"])
        target=result.setdefault(key,{side:_blank() for side in ("before","after")})
        for side in ("before","after"):
            data=record[side];out=target[side]
            _require(sum(data["types"].values())==data["present"])
            out["occurrences"]+=data["present"]
            out["types"].update(data["types"])
            out["empty_objects"]+=data["empty_objects"]
            out["empty_arrays"]+=data["empty_arrays"]
    return result


def _rate(bn,bd,an,ad):
    if not bd or not ad:return EMPTY
    delta=an*bd-bn*ad
    return "increased" if delta>0 else "decreased" if delta<0 else "unchanged"


def _verify_snapshot(actual,projected,docs):
    for k in ("occurrences","types","empty_objects","empty_arrays"):
        _require(actual[k]==projected[k])
    p,n,z,nz=(actual[k] for k in ("documents_present","occurrences","documents_with_null","documents_with_nonnull"))
    _require(0<=p<=docs and p<=n and z<=p and nz<=p and z+nz>=p and
             actual["documents_absent"]+p==docs and sum(actual["types"].values())==n and
             z<=actual["types"].get("null",0) and nz<=n-actual["types"].get("null",0) and
             actual["empty_objects"]<=actual["types"].get("object",0) and
             actual["empty_arrays"]<=actual["types"].get("array",0))


def compare(before,after,mode):
    """Collapse array index positions to fixed any_index segments after exact L15 validation."""
    pin=verify_source_pin()
    from portable_lattice.l15.nested_shape import compare as positional_compare
    # Exact reviewed L15 validates mode and every original document before our traversal.
    original=positional_compare(before,after,mode)
    bdocs,adocs=([before],[after]) if mode=="value" else (before,after)
    bn,an=len(bdocs),len(adocs)
    comparable=bool(bn and an)
    _require((original["documents_before"],original["documents_after"],original["comparison_available"])==(bn,an,comparable))
    paths=set();budget=[0]
    _path_budget(paths,budget,())
    b=_scan(bdocs,paths,budget);a=_scan(adocs,paths,budget)
    expected=_oracle_projection(original)
    _require(set(expected)==paths)
    entries=[]
    for path in sorted(paths):
        left=_snapshot(b.get(path,_blank()),bn);right=_snapshot(a.get(path,_blank()),an)
        _verify_snapshot(left,expected[path]["before"],bn)
        _verify_snapshot(right,expected[path]["after"],an)
        if not comparable:presence=EMPTY
        elif not left["documents_present"]:presence="introduced"
        elif not right["documents_present"]:presence="removed"
        else:presence="observed_on_both_sides"
        bt,at=set(left["types"]),set(right["types"])
        entries.append({"path":_segments(path),"before":left,"after":right,"presence_change":presence,
                        "types_added":sorted(at-bt) if comparable else [],
                        "types_removed":sorted(bt-at) if comparable else [],
                        "absent_rate_change":_rate(left["documents_absent"],bn,right["documents_absent"],an),
                        "null_document_rate_change":_rate(left["documents_with_null"],bn,right["documents_with_null"],an),
                        "nonnull_document_rate_change":_rate(left["documents_with_nonnull"],bn,right["documents_with_nonnull"],an)})
    bnodes=sum(r["before"]["occurrences"] for r in entries)
    anodes=sum(r["after"]["occurrences"] for r in entries)
    _require((bnodes,anodes)==(original["nodes_before"],original["nodes_after"]))
    r={"schema":"pocket.lattice.l15c.wildcard_array_shape.v1","l15_source_sha256":pin,
       "observation_only":True,"source_completeness_verified":False,"array_identity_inferred":False,
       "mode":mode,"documents_before":bn,"documents_after":an,"nodes_before":bnodes,"nodes_after":anodes,
       "comparison_available":comparable,"positional_aggregate_verified":True,"paths":entries}
    if len(stable(r))>MAX_OUTPUT_BYTES:raise ValueError("wildcard output bound exceeded")
    return r


def _object(pairs):
    obj={}
    for key,value in pairs:
        if key in obj:raise ValueError("duplicate JSON key")
        obj[key]=value
    return obj


def _int(token):
    if len(token)>17:raise ValueError("numeric token limit")
    n=int(token)
    if abs(n)>MAX_INTEGER:raise ValueError("integer outside portable range")
    return n


def _float(token):
    if len(token)>512:raise ValueError("numeric token limit")
    n=float(token)
    if not math.isfinite(n):raise ValueError("nonfinite number")
    return n


def _constant(_):
    raise ValueError("nonfinite JSON value")


def decode(raw):
    if type(raw) is not bytes or len(raw)>MAX_INPUT_BYTES:raise ValueError("input byte bound exceeded")
    try:
        obj=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_object,
                       parse_int=_int,parse_float=_float,parse_constant=_constant)
    except (ValueError,UnicodeError,OverflowError,RecursionError):
        raise ValueError("invalid JSON input") from None
    if type(obj) is not dict or set(obj)!={"before","after","mode"}:raise ValueError("invalid wildcard envelope")
    return obj


def main():
    try:
        result=compare(**decode(sys.stdin.buffer.read(MAX_INPUT_BYTES+1)))
        payload=stable(result)
    except (ValueError,OverflowError,RecursionError):
        sys.stderr.buffer.write(b'{"error":{"code":"INVALID_INPUT","message":"Expected a bounded valid L15-C shape request."}}\n')
        return 2
    except (RuntimeError,OSError,ImportError,KeyError,TypeError):
        sys.stderr.buffer.write(b'{"error":{"code":"INTEGRITY_FAILURE","message":"Pinned source or wildcard invariant failed."}}\n')
        return 2
    sys.stdout.buffer.write(payload+b"\n")
    return 0

if __name__=="__main__":raise SystemExit(main())
