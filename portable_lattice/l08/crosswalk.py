"""L08 — explicit, effective-version category crosswalk audit (stdlib, offline)."""
from collections import Counter, defaultdict
import json
import math
import sys

MAX_CATEGORIES = 1000
MAX_EDGES = 10000
MAX_VERSIONS = 32
MAX_INPUT_BYTES = 2 * 1024 * 1024
MAX_STRING_BYTES = 512
MAX_INT_BITS = 2048


def _text(v):
    if type(v) is not str or len(v) > MAX_STRING_BYTES:
        raise ValueError("invalid_string")
    try:
        if len(v.encode("utf-8", "strict")) > MAX_STRING_BYTES:
            raise ValueError("invalid_string")
    except UnicodeEncodeError:
        raise ValueError("invalid_string") from None
    return v


def _version(v):
    if not _text(v).strip():
        raise ValueError("invalid_version")
    return v


def _typed(v):
    if type(v) is bool:
        return ("boolean", v)
    if type(v) is int:
        if v.bit_length() > MAX_INT_BITS:
            raise ValueError("invalid_integer")
        return ("integer", v)
    if type(v) is float:
        if not math.isfinite(v):
            raise ValueError("nonfinite_number")
        return ("real", 0.0 if v == 0 else v)
    if type(v) is str:
        return ("string", _text(v))
    raise ValueError("invalid_category")


def _vocab(rows):
    if type(rows) is not list or len(rows) > MAX_CATEGORIES:
        raise ValueError("invalid_vocab")
    seen = set()
    for raw in rows:
        key = _typed(raw)
        if key in seen:
            raise ValueError("duplicate_category")
        seen.add(key)
    return seen


def _keys(value, expected):
    if type(value) is not dict or set(value) != expected:
        raise ValueError("invalid_schema")


def _project(keys):
    return [key[1] for key in sorted(keys)]


def _audit_version(edges, sources, targets, cardinality):
    forward, reverse = defaultdict(set), defaultdict(set)
    duplicates, unknown = [], []
    for (a,b), n in sorted(edges.items()):
        if n > 1:
            duplicates.append({"source":a[1],"target":b[1],"count":n})
        if a not in sources or b not in targets:
            unknown.append({"source":a[1],"target":b[1],"count":n,
                            "unknown_source":a not in sources,"unknown_target":b not in targets})
            continue
        forward[a].add(b)
        reverse[b].add(a)
    conflicts = [{"source":a[1],"targets":_project(bs)}
                 for a,bs in sorted(forward.items()) if len(bs)>1]
    violations = [{"target":b[1],"sources":_project(as_)}
                  for b,as_ in sorted(reverse.items()) if len(as_)>1 and cardinality=="one_to_one"]
    missing = _project(sources - forward.keys())
    uncovered = _project(targets - reverse.keys())
    result = {
        "counts":{"edges":sum(edges.values()),"unique_valid_edges":sum(len(v) for v in forward.values()),
                  "mapped_sources":len(forward),"covered_targets":len(reverse)},
        "unmapped_sources":missing,"uncovered_targets":uncovered,
        "duplicate_edges":duplicates,"unknown_edges":unknown,
        "conflicting_sources":conflicts,"cardinality_violations":violations,
    }
    result["valid"] = not any((missing, uncovered, duplicates, unknown, conflicts, violations))
    return result,forward


def audit(spec: dict) -> dict:
    """Return an audit for each explicit version; never fill in a missing edge."""
    _keys(spec,{"source_vocab","target_vocab","selected_version","cardinality","edges"})
    source, target = _vocab(spec["source_vocab"]), _vocab(spec["target_vocab"])
    selected = _version(spec["selected_version"])
    mode=spec["cardinality"]
    if type(mode) is not str or mode not in ("one_to_one","many_to_one"):
        raise ValueError("invalid_cardinality")
    edges=spec["edges"]
    if type(edges) is not list or len(edges)>MAX_EDGES:
        raise ValueError("invalid_edges")
    groups={selected:Counter()}
    for edge in edges:
        _keys(edge,{"source","target","version"})
        ver=_version(edge["version"])
        if ver not in groups:
            if len(groups)>=MAX_VERSIONS:
                raise ValueError("too_many_versions")
            groups[ver]=Counter()
        groups[ver][_typed(edge["source"]),_typed(edge["target"])]+=1
    receipt, selected_map = _audit_version(groups[selected],source,target,mode)
    other, diffs = [],[]
    for ver in sorted(groups):
        if ver==selected:
            continue
        earlier, other_map = _audit_version(groups[ver],source,target,mode)
        other.append({"version":ver,"audit":earlier})
        for a in sorted(selected_map.keys() & other_map.keys()):
            if selected_map[a] != other_map[a]:
                diffs.append({"version":ver,"source":a[1],
                              "other_targets":_project(other_map[a]),
                              "selected_targets":_project(selected_map[a])})
    present=bool(groups[selected])
    return {"selected_version":selected,"selected_version_present":present,
            "cardinality":mode,"valid":present and receipt["valid"],"selected":receipt,
            "other_versions":other,"version_differences":diffs}


def _unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:
            raise ValueError("duplicate_json_key")
        d[k]=v
    return d


def _nonfinite(_):
    raise ValueError("nonfinite_number")


def _parse_int(raw):
    if len(raw)>620:
        raise ValueError("invalid_integer")
    return int(raw)


def _parse_float(raw):
    if len(raw)>620:
        raise ValueError("invalid_number")
    v=float(raw)
    if not math.isfinite(v):
        raise ValueError("nonfinite_number")
    return v


def main():
    raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
    try:
        if len(raw)>MAX_INPUT_BYTES:
            raise ValueError("input_too_large")
        spec=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_unique,
                        parse_constant=_nonfinite,parse_int=_parse_int,parse_float=_parse_float)
        r=audit(spec)
    except (UnicodeError,json.JSONDecodeError,RecursionError):
        r={"error":"invalid_json"}
        status=2
    except ValueError as exc:
        r={"error":str(exc)}
        status=2
    else:
        status=0
    print(json.dumps(r,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")))
    return status


if __name__=="__main__":
    raise SystemExit(main())

