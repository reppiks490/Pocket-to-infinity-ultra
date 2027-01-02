"""Exact closed-interval compatibility frontier for one declared synthetic group."""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from portable_lattice.l18 import reconcile
from portable_lattice.l18.intervals import bounds_audit

MAX_SOURCES=128
MAX_INPUT=2*1024*1024
MAX_OUTPUT=2*1024*1024

def _require(c):
    if not c:raise ValueError("invalid compatibility frontier request")

def _canon(q):
    return json.dumps(q,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")

def audit(req):
    """Unique source claim per explicitly declared, literal compatible context."""
    reconcile._schema(req,{"group_id","claims"})
    label=reconcile._label(req["group_id"])
    claims=req["claims"]
    _require(type(claims) is list and 2<=len(claims)<=MAX_SOURCES)
    for r in claims:reconcile._schema(r,bounds_audit.CLAIM_KEYS)
    # Independently validate endpoint domains and literal context by actual L18-B.
    upstream=bounds_audit.audit(claims)
    _require(len(upstream["groups"])==1 and upstream["groups"][0]["qualified"])
    _require(upstream["counts"]["input_claims"]==upstream["counts"]["unique_claims"]==len(claims))
    _require(upstream["counts"]["duplicate_extra_rows"]==0 and upstream["counts"]["conflicting_revision_ids"]==0)
    group=upstream["groups"][0]
    _require(group["source_count"]==len(claims))
    intervals={}
    revisions={}
    for r in claims:
        s=r["source_id"]
        _require(s not in intervals)
        intervals[s]=(reconcile._decimal(r["lower"]),reconcile._decimal(r["upper"]))
        revisions[s]=r["revision_id"]
    names=sorted(intervals)
    # Any nonempty maximum-support region contains a source interval endpoint.
    # At each closed endpoint include starts and ends together. Record *all*
    # distinct tied maximum-support sets; a set's intersection is one closed range.
    coordinates=sorted({p for pair in intervals.values() for p in pair})
    supports=[]
    for x in coordinates:
        supports.append(tuple(s for s in names if intervals[s][0]<=x<=intervals[s][1]))
    maximum=max(map(len,supports))
    maximum_sets=sorted({s for s in supports if len(s)==maximum})
    regions=[]
    for members in maximum_sets:
        lo=max(intervals[s][0] for s in members)
        hi=min(intervals[s][1] for s in members)
        if lo>hi:raise RuntimeError("nonempty closed intersection invariant")
        regions.append((lo,hi,members))
    regions.sort()
    if maximum==len(names):
        if len(regions)!=1 or group["intersection"]!={"lower":reconcile._text(regions[0][0]),"upper":reconcile._text(regions[0][1])}:
            raise RuntimeError("full intersection mismatch")
    elif group["intersection"] is not None:raise RuntimeError("full intersection mismatch")
    for a,b in zip(regions,regions[1:]):
        if a[1]>=b[0]:raise RuntimeError("different maximum support regions cannot overlap or touch")
    sensitivity=[]
    for s in names:
        # Hypothetical one-source absence sensitivity only, not actual omission.
        # Its surviving endpoints are a subset of original endpoints.
        surviving=max(len(members)-(s in members) for members in supports)
        if not maximum-1<=surviving<=maximum:raise RuntimeError("sensitivity invariant")
        membership=sum(s in members for _,_,members in regions)
        sensitivity.append(dict(source_id=s,revision_id=revisions[s],
            maximum_region_membership_count=membership,
            maximum_region_membership="all" if membership==len(regions) else "some" if membership else "none",
            hypothetical_maximum_without_source=surviving,
            hypothetical_minimum_exclusions_without_source=len(names)-1-surviving,
            maximum_support_decrease=maximum-surviving))
    return dict(schema="pocket.lattice.l18.compatibility_frontier.v1",group_id=label,
        scope="one caller-declared supplied closed-interval context; no source removal or truth inference",
        context={k:group[k] for k in ("measurement_id","window_start","window_end","unit")},
        source_count=len(names),source_revisions=[dict(source_id=s,revision_id=revisions[s]) for s in names],
        maximum_compatible_sources=maximum,minimum_exclusion_cardinality=len(names)-maximum,
        multi_source_compatibility_available=maximum>=2,
        tied_maximum_region_count=len(regions),
        maximum_regions=[dict(lower=reconcile._text(lo),upper=reconcile._text(hi),source_ids=list(members)) for lo,hi,members in regions],
        source_sensitivity=sensitivity,upstream_pair_counts=group["pair_counts"],
        upstream_full_intersection=group["intersection"],
        exact_closed_interval_arithmetic=True,actual_source_removal_performed=False,
        source_truth_verified=False,population_probability_estimated=False,
        canonical_input_sha256=hashlib.sha256(_canon(dict(group_id=label,claims=sorted(claims,key=lambda r:r["source_id"])))).hexdigest(),
        validated_upstream_sha256=hashlib.sha256(_canon(upstream)).hexdigest())

def run(raw):
    _require(type(raw) is bytes and len(raw)<=MAX_INPUT)
    req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=reconcile._unique,
                   parse_int=reconcile._number,parse_float=reconcile._number,parse_constant=reconcile._number)
    return audit(req)

def main():
    try:
        data=_canon(run(sys.stdin.buffer.read(MAX_INPUT+1)))
        _require(len(data)<=MAX_OUTPUT)
    except (ValueError,TypeError,RecursionError,OverflowError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected one bounded explicit synthetic interval group."}}',file=sys.stderr)
        return 2
    sys.stdout.buffer.write(data+b"\n")
    return 0

if __name__=="__main__":raise SystemExit(main())
