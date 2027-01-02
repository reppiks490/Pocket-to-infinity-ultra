"""Fixed bounded range-to-grid matching; no actual timestamp imputation."""
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path
from collections import deque
ROOT=Path(__file__).resolve().parent.parent
PIN="eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868"
try:
    if hashlib.sha256((ROOT/"grid_coverage.py").read_bytes()).hexdigest()!=PIN:raise ValueError()
except (OSError,ValueError):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
sys.path.insert(0,str(ROOT))
import grid_coverage as old
MAX_BYTES=262144
MAX_RANGES=64
MAX_BUCKETS=64
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def digest(v):return hashlib.sha256(canon(v).encode("ascii")).hexdigest()
def bad():raise ValueError("INVALID_INPUT")
def matching(edges,n,excluded=None):
    """Deterministic augmenting-path maximum cardinality matching."""
    right={}
    def augment(i,seen):
        for j in edges[i]:
            if j==excluded or j in seen:continue
            seen.add(j)
            if j not in right or augment(right[j],seen):
                right[j]=i;return True
        return False
    for i in range(len(edges)):augment(i,set())
    return {i:j for j,i in right.items()}
def certificate(edges,n,match):
    """König cover and Hall set from alternating reachability."""
    inv={j:i for i,j in match.items()}
    L=set(range(len(edges)))-set(match);R=set();queue=deque(sorted(L))
    while queue:
        i=queue.popleft()
        for j in edges[i]:
            if match.get(i)==j or j in R:continue
            R.add(j)
            if j in inv and inv[j] not in L:
                L.add(inv[j]);queue.append(inv[j])
    coverL=set(range(len(edges)))-L
    # Independently verify both dual feasibility and equal cardinality.
    if len(match)!=len(set(match.values())) or any(j not in edges[i] for i,j in match.items()):bad()
    if any(i not in coverL and j not in R for i,es in enumerate(edges) for j in es):bad()
    if len(coverL)+len(R)!=len(match):bad()
    actualN=set().union(*(set(edges[i]) for i in L))
    if actualN!=R or len(L)-len(R)!=len(edges)-len(match):bad()
    return (sorted(coverL),sorted(R),sorted(L))
def audit(req):
    if type(req) is not dict or set(req)!={"start","end","step_seconds","observations"}:bad()
    begin,finish=old._timestamp(req["start"]),old._timestamp(req["end"])
    step=req["step_seconds"]
    if type(step) is not int or not 1<=step<=old.MAX_STEP or finish<begin:bad()
    duration=old._seconds(finish-begin);n=(duration+step-1)//step
    obs=req["observations"]
    if n>MAX_BUCKETS or type(obs) is not list or len(obs)>MAX_RANGES:bad()
    points=[begin+dt.timedelta(seconds=i*step) for i in range(n)]
    ids=[];edges=[];observations=[]
    for r in obs:
        if type(r) is not dict or set(r)!={"id","earliest","end_exclusive"}:bad()
        ident=r["id"]
        if type(ident) is not str or not ident.strip() or len(ident.encode("utf-8","strict"))>128 or ident in ids:bad()
        a,b=old._timestamp(r["earliest"]),old._timestamp(r["end_exclusive"])
        if b<=a:bad()
        es=[j for j,t in enumerate(points) if a<=t<b]
        ids.append(ident);edges.append(es)
        observations.append(dict(id=ident,earliest=r["earliest"],end_exclusive=r["end_exclusive"],feasible_bucket_indices=es))
    match=matching(edges,n);K=len(match)
    cL,cR,hL=certificate(edges,n,match)
    buckets=[]
    connected=set().union(*(set(es) for es in edges))
    for j,t in enumerate(points):
        without=len(matching(edges,n,excluded=j))
        if without not in (K,K-1):bad()
        status="uncoverable" if j not in connected else "forced" if without<K else "optional"
        # Every nonisolated right vertex can occur in *a* maximum matching:
        # if currently unmatched, swap its edge for the matched neighbor edge.
        # No actual observation timestamp is selected by this witness.
        buckets.append(dict(index=j,grid_timestamp=old._format(t),status=status,maximum_without_bucket=without))
    counts={s:sum(b["status"]==s for b in buckets) for s in ("forced","optional","uncoverable")}
    return dict(schema="pocket.lattice.l03.uncertain_grid.v1",scope="Declared ranges only; maximum one-to-one distinct grid coverage, not actual observation, timestamp, minimum occupancy or source truth.",input_sha256=digest(req),reviewed_grid_sha256=PIN,start=req["start"],end=req["end"],step_seconds=step,actual_timestamps_inferred=False,expected_buckets=n,total_observations=len(obs),maximum_distinct_coverage=K,unmatched_at_maximum_coverage=len(obs)-K,maximum_coverage_fraction={"numerator":K,"denominator":n} if n else None,classification_counts=counts,observations=observations,buckets=buckets,maximum_matching_witness=[dict(observation_id=ids[i],bucket_index=j) for i,j in sorted(match.items())],minimum_vertex_cover=dict(observation_ids=[ids[i] for i in cL],bucket_indices=cR,size=K),hall_bottleneck=dict(observation_ids=[ids[i] for i in hL],neighbor_bucket_indices=cR,deficiency=len(obs)-K))
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:bad()
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=old._object,parse_int=old._integer,parse_float=old._non_integer,parse_constant=old._non_integer)
        output=audit(req)
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError,KeyError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    print(canon(output));return 0
if __name__=="__main__":raise SystemExit(main())
