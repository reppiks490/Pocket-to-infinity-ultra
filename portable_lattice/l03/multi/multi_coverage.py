"""L03-B: exact multi-source observation coverage, using reviewed L03."""
from collections import defaultdict,Counter
from itertools import combinations
from pathlib import Path
import hashlib,json,sys

PIN="eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868"
PARENT_ZIP_SHA256="7283df11413b6eb45c03adc7f99161188b23b9c8860bc8a54aba7d8ccf9484ee"
if hashlib.sha256((Path(__file__).resolve().parents[1]/"grid_coverage.py").read_bytes()).hexdigest()!=PIN:
    raise ValueError("reviewed_dependency_mismatch")
from portable_lattice.l03 import grid_coverage

MAX_SOURCES=16
MAX_TOTAL_OBSERVATIONS=20000
MAX_INPUT_BYTES=1048576

def _keys(v,k):
    if type(v) is not dict or set(v)!=k:raise ValueError("invalid_schema")
def _label(v):
    if type(v) is not str or len(v)>128 or not v.strip():raise ValueError("invalid_source_id")
    try:
        if len(v.encode("utf-8","strict"))>128:raise ValueError("invalid_source_id")
    except UnicodeEncodeError:raise ValueError("invalid_source_id") from None
    return v
def _canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
def _sha(v):return hashlib.sha256(_canon(v)).hexdigest()

def audit(spec:dict)->dict:
    _keys(spec,{"start","end","step_seconds","sources"})
    start,end,step=spec["start"],spec["end"],spec["step_seconds"]
    sources=spec["sources"]
    if type(sources) is not list or not 1<=len(sources)<=MAX_SOURCES:raise ValueError("invalid_sources")
    by_id={};total=0
    for src in sources:
        _keys(src,{"source_id","observations"})
        sid=_label(src["source_id"]);obs=src["observations"]
        if sid in by_id:raise ValueError("duplicate_source_id")
        if type(obs) is not list:raise ValueError("invalid_observations")
        total+=len(obs)
        if total>MAX_TOTAL_OBSERVATIONS:raise ValueError("too_many_observations")
        by_id[sid]=obs
    receipts=[];sets={};membership=defaultdict(list)
    for sid,obs in sorted(by_id.items()):
        r=grid_coverage.coverage(start,end,step,obs)
        receipts.append({"source_id":sid,"receipt_sha256":_sha(r),"receipt":r})
        points={p["timestamp"] for p in r["observed_points"]}
        sets[sid]=points
        for ts in sorted(points):membership[ts].append(sid)
    ids=sorted(sets)
    combined=grid_coverage.coverage(start,end,step,sorted(membership))
    expected=combined["expected_buckets"];union=len(membership)
    hist=Counter(len(ids_here) for ids_here in membership.values())
    hist[0]=expected-union;common=hist[len(ids)]
    exclusive=Counter(s[0] for s in membership.values() if len(s)==1)
    pairwise=[{"left":a,"right":b,"intersection":len(sets[a]&sets[b])} for a,b in combinations(ids,2)]
    fraction=lambda n:{"numerator":n,"denominator":expected} if expected else None
    return {"schema":"pocket-lattice-l03-multi-v1","observation_only":True,
            "grid":{"start":start,"end":end,"step_seconds":step},"reviewed_l03_sha256":PIN,
            "parent_zip_sha256":PARENT_ZIP_SHA256,"source_count":len(ids),
            "counts":{"expected":expected,"union":union,"common":common,"uncovered":expected-union},
            "union_fraction":fraction(union),"common_fraction":fraction(common),
            "sources":receipts,"source_exclusive":[{"source_id":i,"count":exclusive[i]} for i in ids],
            "pairwise":pairwise,"all_source_gaps":combined["gap_ranges"],
            "multiplicity_histogram":[{"sources":i,"buckets":hist[i]} for i in range(len(ids)+1)],
            "observed_membership":[{"timestamp":ts,"source_ids":s,"multiplicity":len(s)}
                                   for ts,s in sorted(membership.items())]}
def _unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate_json_key")
        d[k]=v
    return d
def _integer(raw):
    if len(raw)>10:raise ValueError("integer_too_large")
    return int(raw)
def _other(_):raise ValueError("unexpected_numeric_value")
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        if len(raw)>MAX_INPUT_BYTES:raise ValueError("input_too_large")
        r=audit(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_unique,parse_int=_integer,parse_float=_other,parse_constant=_other))
    except (UnicodeError,RecursionError,json.JSONDecodeError):r={"error":"invalid_json"};code=2
    except ValueError:r={"error":"invalid_multi_source_request"};code=2
    else:code=0
    print(_canon(r).decode("ascii"));return code
if __name__=="__main__":raise SystemExit(main())

