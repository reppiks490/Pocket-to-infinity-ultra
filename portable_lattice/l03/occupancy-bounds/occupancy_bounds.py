"""Conditional sharp distinct occupancy over declared feasible grid points."""
import hashlib,json,sys,types
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS={'portable_lattice/l03/grid_coverage.py': {'bytes': 5739, 'git_blob': '4c1f1d1ab22752cfadf81a7676f7c11cc3334362', 'sha256': 'eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868'}, 'portable_lattice/l03/uncertain-grid/uncertain_grid.py': {'bytes': 5617, 'git_blob': '007b9d6a1d4c63708da65200a5f74989d72555bb', 'sha256': 'a7e58dac28f4e411748331f876db8c039bb73307838145ab890f5ae6e68f3f22'}}
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def bad():raise ValueError("INVALID_INPUT")
# Read the fixed two-source closure, verify both exact buffers before activation.
BUFFERS={}
try:
    for path,pin in PINS.items():
        with (ROOT/path).open("rb") as f:source=f.read(pin["bytes"]+1)
        if len(source)!=pin["bytes"] or sha(source)!=pin["sha256"]:bad()
        BUFFERS[path]=source
except (OSError,ValueError):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
def load(name,path):
    module=types.ModuleType(name);module.__file__=str(ROOT/path)
    exec(compile(BUFFERS[path],module.__file__,"exec",dont_inherit=True),module.__dict__)
    return module
# The original L03-A import is fixed; bind it to the exact verified root
# instead of permitting its independent import to read unverified .pyc bytes.
if "grid_coverage" in sys.modules:raise SystemExit(2)
old=load("grid_coverage","portable_lattice/l03/grid_coverage.py")
sys.modules["grid_coverage"]=old
saved_path=sys.path[:]
upstream=load("_reviewed_uncertain_grid","portable_lattice/l03/uncertain-grid/uncertain_grid.py")
sys.path[:]=saved_path
if upstream.old is not old:raise SystemExit(2)
del BUFFERS
MAX_BYTES=262144
def assignment(ids,choices):
    return [dict(observation_id=i,bucket_index=choices[i]) for i in ids]
def minimum(ids,edges):
    selected=[];certificate=[]
    # Earliest finishing interval, stab at its rightmost feasible point.
    for i in sorted(ids,key=lambda i:(edges[i][-1],edges[i][0],i)):
        if not set(selected).intersection(edges[i]):
            selected.append(edges[i][-1]);certificate.append(i)
    cs=[set(edges[i]) for i in certificate]
    if len(selected)!=len(certificate) or any(a&b for j,a in enumerate(cs) for b in cs[j+1:]):bad()
    choices={i:min(set(selected).intersection(edges[i])) for i in ids}
    if set(choices.values())!=set(selected):bad()
    return len(selected),dict(stabbing_bucket_indices=selected,pairwise_disjoint_observation_ids=certificate,hypothetical_assignment=assignment(ids,choices))
def maximum(ids,edges,proof):
    rows=proof["maximum_matching_witness"]
    choices={r["observation_id"]:r["bucket_index"] for r in rows}
    K=proof["maximum_distinct_coverage"];selected=set(choices.values())
    if len(rows)!=K or len(choices)!=K or len(selected)!=K or any(i not in edges or b not in edges[i] for i,b in choices.items()):bad()
    cover=proof["minimum_vertex_cover"];L=set(cover["observation_ids"]);R=set(cover["bucket_indices"])
    if len(L)+len(R)!=K or any(i not in L and b not in R for i in ids for b in edges[i]):bad()
    # Any unmatched observation has a matched neighbor, because otherwise the
    # matching could be augmented. Reuse an already occupied point for it.
    for i in ids:
        if i not in choices:
            feasible=selected.intersection(edges[i])
            if not feasible:bad()
            choices[i]=min(feasible)
    if set(choices)!=set(ids) or set(choices.values())!=selected or any(b not in edges[i] for i,b in choices.items()):bad()
    return K,dict(occupied_bucket_indices=sorted(selected),matching_witness=rows,minimum_vertex_cover=cover,hypothetical_assignment=assignment(ids,choices))
def audit(req):
    proof=upstream.audit(req)
    ids=[o["id"] for o in proof["observations"]]
    edges={o["id"]:o["feasible_bucket_indices"] for o in proof["observations"]}
    if len(ids)!=len(edges) or any(e and e!=list(range(e[0],e[-1]+1)) for e in edges.values()):bad()
    empty=[i for i in ids if not edges[i]]
    bounds=None;lo=None;hi=None
    if not empty:
        a,lo=minimum(ids,edges);b,hi=maximum(ids,edges,proof)
        if not 0<=a<=b<=min(len(ids),proof["expected_buckets"]):bad()
        bounds=[a,b]
    return dict(schema="pocket.lattice.l03.conditional_occupancy_bounds.v1",scope="Conditional every supplied observation chooses one feasible grid point, with sharing allowed. Hypothetical extremal witnesses only; no actual observation timestamp, source truth, off-grid occupancy or probability inference.",actual_timestamps_inferred=False,conditional_feasible=not empty,conditional_distinct_occupancy_bounds=bounds,empty_feasible_observation_ids=empty,minimum_certificate=lo,maximum_certificate=hi,upstream=proof,upstream_sha256=sha(canon(proof).encode("ascii")),dependency_pins=PINS)
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:bad()
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=old._object,parse_int=old._integer,parse_float=old._non_integer,parse_constant=old._non_integer)
        result=audit(req)
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError,KeyError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    print(canon(result));return 0
if __name__=="__main__":raise SystemExit(main())
