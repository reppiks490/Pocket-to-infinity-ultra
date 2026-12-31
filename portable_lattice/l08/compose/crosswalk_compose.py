"""L08-B: fixed two-stage typed categorical crosswalk composition."""
import hashlib
import json
import math
from pathlib import Path
import sys
from collections import defaultdict

SOURCE_SHA256="c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee"
SOURCE_BYTES=6323
ORIGIN_L20_SHA256="795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f"
MAX_CATEGORIES=256
MAX_EDGES=2048
MAX_INPUT_BYTES=1_048_576
MAX_OUTPUT_BYTES=2_097_152
MAX_INT_BITS=2048
KEYS={"source_vocab","target_vocab","selected_version","cardinality","edges"}
TYPE_NAMES={bool:"boolean",int:"integer",float:"real",str:"string"}


def stable(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,
                      separators=(",",":")).encode("ascii")


def _digest(value):
    return hashlib.sha256(stable(value)).hexdigest()


def verify_source_pin():
    path=Path(__file__).resolve().parents[1]/"crosswalk.py"
    if (not path.is_file() or path.resolve()!=path or path.stat().st_size!=SOURCE_BYTES or
            hashlib.sha256(path.read_bytes()).hexdigest()!=SOURCE_SHA256):
        raise RuntimeError("pinned L08 source mismatch")
    return SOURCE_SHA256


def _require(ok):
    if not ok:raise RuntimeError("crosswalk audit/composition invariant failed")


def _key(value):
    # Independently project validated categories with precisely L08's typed
    # equivalence including signed binary64 real zero normalization.
    t=type(value)
    if t not in TYPE_NAMES:raise ValueError("unsupported category")
    return TYPE_NAMES[t],0.0 if t is float and value==0 else value


def _category(key):
    return {"type":key[0],"value":key[1]}


def _shape(spec):
    if type(spec) is not dict or set(spec)!=KEYS:
        raise ValueError("invalid crosswalk stage schema")
    if any(type(spec[k]) is not list or not 1<=len(spec[k])<=MAX_CATEGORIES
           for k in ("source_vocab","target_vocab")):
        raise ValueError("category vocabulary exceeds composition bounds or empty")
    if type(spec["edges"]) is not list or len(spec["edges"])>MAX_EDGES:
        raise ValueError("edge count exceeds composition bound")


def _input_budget(first,second):
    # Only after L08 verifies flat scalar category/edge fields and their lengths.
    encoder=json.JSONEncoder(sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":"))
    size=0
    for part in encoder.iterencode({"a_to_b":first,"b_to_c":second}):
        size+=len(part)
        if size>MAX_INPUT_BYTES:raise ValueError("canonical composition input exceeds byte bound")


def _reverse(mapping):
    rev=defaultdict(list)
    for a,b in mapping.items():rev[b].append(a)
    return {target:sorted(sources) for target,sources in sorted(rev.items())}


def _actual_mode(reverse):
    return "one_to_one" if all(len(v)==1 for v in reverse.values()) else "many_to_one"


def _loss_groups(reverse):
    return [{"target":_category(target),"sources":[_category(s) for s in sources],"source_count":len(sources)}
            for target,sources in reverse.items() if len(sources)>1]


def _stage(spec,receipt):
    if receipt["valid"] is not True or receipt["selected_version_present"] is not True or receipt["selected"]["valid"] is not True:
        raise ValueError("selected crosswalk stage is invalid or absent")
    selected=spec["selected_version"]
    source={_key(s) for s in spec["source_vocab"]}
    target={_key(s) for s in spec["target_vocab"]}
    # Independently reconstitute the selected edges, no version inference/fallback.
    mapping={}
    count=0
    for edge in spec["edges"]:
        if edge["version"]!=selected:continue
        a,b=_key(edge["source"]),_key(edge["target"])
        _require(a in source and b in target and a not in mapping)
        mapping[a]=b
        count+=1
    rev=_reverse(mapping)
    selected_counts=receipt["selected"]["counts"]
    _require(count>0 and set(mapping)==source and set(rev)==target and
             receipt["selected_version"]==selected and receipt["cardinality"]==spec["cardinality"] and
             selected_counts=={"edges":count,"unique_valid_edges":count,"mapped_sources":len(source),
                               "covered_targets":len(target)} and
             not any(receipt["selected"][k] for k in ("unmapped_sources","uncovered_targets","duplicate_edges",
                     "unknown_edges","conflicting_sources","cardinality_violations")) and
             (spec["cardinality"]!="one_to_one" or _actual_mode(rev)=="one_to_one"))
    evidence={"selected_version":selected,"selected_version_present":True,
              "cardinality":spec["cardinality"],"valid":True,"selected":receipt["selected"],
              "other_version_count":len(receipt["other_versions"]),
              "other_invalid_version_count":sum(not v["audit"]["valid"] for v in receipt["other_versions"]),
              "full_audit_sha256":_digest(receipt)}
    return source,target,mapping,rev,evidence


def compose(a_to_b,b_to_c):
    """Compose two explicitly selected valid audits, requiring exact typed B equality."""
    _shape(a_to_b);_shape(b_to_c)
    pin=verify_source_pin()
    from portable_lattice.l08.crosswalk import audit
    first_audit,second_audit=audit(a_to_b),audit(b_to_c)
    _input_budget(a_to_b,b_to_c)
    a,b,first,rev1,evidence1=_stage(a_to_b,first_audit)
    b2,c,second,rev2,evidence2=_stage(b_to_c,second_audit)
    if b!=b2:
        raise ValueError("middle typed vocabularies do not match exactly")
    final={x:second[first[x]] for x in sorted(a)}
    rev3=_reverse(final)
    _require(set(final)==a and set(rev3)==c)
    witnesses=[{"source":_category(x),"middle":_category(first[x]),"target":_category(final[x])}
               for x in sorted(a)]
    actual1,actual2,actual3=(_actual_mode(r) for r in (rev1,rev2,rev3))
    loss1,loss2,loss3=(_loss_groups(r) for r in (rev1,rev2,rev3))
    reductions={"a_to_b":len(a)-len(b),"b_to_c":len(b)-len(c),"a_to_c":len(a)-len(c)}
    _require(all(reductions[k]==sum(g["source_count"]-1 for g in groups)
                 for k,groups in zip(("a_to_b","b_to_c","a_to_c"),(loss1,loss2,loss3))) and
             reductions["a_to_c"]==reductions["a_to_b"]+reductions["b_to_c"])
    inverse=([{"target":_category(t),"source":_category(sources[0])} for t,sources in rev3.items()]
             if actual3=="one_to_one" else None)
    result={"schema":"pocket.lattice.l08b.two_stage_crosswalk.v1","l08_source_sha256":pin,
            "observation_only":True,"source_completeness_verified":False,"entity_identity_inferred":False,
            "stage_audits":{"a_to_b":evidence1,"b_to_c":evidence2},
            "counts":{"a_categories":len(a),"b_categories":len(b),"c_categories":len(c),
                      "witnesses":len(witnesses),"final_mappings":len(final)},
            "middle_vocab_exact_typed_match":True,
            "cardinality":{"a_to_b_declared":a_to_b["cardinality"],"a_to_b_actual":actual1,
                           "b_to_c_declared":b_to_c["cardinality"],"b_to_c_actual":actual2,"a_to_c_actual":actual3},
            "witnesses":witnesses,"final_mappings":[{"source":_category(x),"target":_category(final[x])} for x in sorted(a)],
            "loss_groups":{"a_to_b":loss1,"b_to_c":loss2,"a_to_c":loss3},
            "category_reductions":reductions,"inverse":inverse}
    if len(stable(result))>MAX_OUTPUT_BYTES:raise ValueError("output byte bound exceeded")
    return result


def _object(pairs):
    obj={}
    for k,v in pairs:
        if k in obj:raise ValueError("duplicate JSON object key")
        obj[k]=v
    return obj


def _int(token):
    if len(token)>620:raise ValueError("numeric token limit")
    n=int(token)
    if n.bit_length()>MAX_INT_BITS:raise ValueError("integer magnitude limit")
    return n


def _float(token):
    if len(token)>620:raise ValueError("numeric token limit")
    n=float(token)
    if not math.isfinite(n):raise ValueError("nonfinite number")
    return n


def _constant(_):
    raise ValueError("nonfinite JSON value")


def decode(raw):
    if type(raw) is not bytes or len(raw)>MAX_INPUT_BYTES:
        raise ValueError("input byte bound exceeded")
    try:
        obj=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_object,
                       parse_int=_int,parse_float=_float,parse_constant=_constant)
    except (ValueError,UnicodeError,OverflowError,RecursionError):
        raise ValueError("invalid JSON transport") from None
    if type(obj) is not dict or set(obj)!={"a_to_b","b_to_c"}:
        raise ValueError("invalid composition envelope")
    return obj


def main():
    try:
        result=compose(**decode(sys.stdin.buffer.read(MAX_INPUT_BYTES+1)))
        payload=stable(result)
    except (ValueError,OverflowError,RecursionError):
        sys.stderr.buffer.write(b'{"error":{"code":"INVALID_INPUT","message":"Expected two valid bounded selected crosswalks with identical typed middle vocabularies."}}\n')
        return 2
    except (RuntimeError,OSError,ImportError,KeyError,TypeError):
        sys.stderr.buffer.write(b'{"error":{"code":"INTEGRITY_FAILURE","message":"Pinned source or crosswalk invariant failed."}}\n')
        return 2
    sys.stdout.buffer.write(payload+b"\n")
    return 0

if __name__=="__main__":raise SystemExit(main())
