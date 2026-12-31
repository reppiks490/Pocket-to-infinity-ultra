"""Fixed count-only topology of hypothetical full UTC-grid-point assignments."""
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from collections import defaultdict

ROOT=Path(__file__).resolve().parents[3]
PINS=(
    ("portable_lattice/l03/occupancy-spectrum/spectrum.py",9693,"e460143816cbc10069df03274aef42373260df7ebee90cba308c28518047c55a"),
    ("portable_lattice/l03/joint-occupancy/joint_occupancy.py",9551,"d764856028934969be8ccca5fdbe3b511ffd92d58127d5088e430aae1886cc68"),
    ("portable_lattice/l03/occupancy-bounds/occupancy_bounds.py",5541,"28dc781e6a041cdeca82c2409ee4d0bace7cbde379a3f8b7199af5f428908c57"),
    ("portable_lattice/l03/uncertain-grid/uncertain_grid.py",5617,"a7e58dac28f4e411748331f876db8c039bb73307838145ab890f5ae6e68f3f22"),
    ("portable_lattice/l03/grid_coverage.py",5739,"eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868"),
)
D=PINS[0][0];B=PINS[2][0]
MAX_INPUT=512*1024
MAX_D_INPUT=256*1024
MAX_OUTPUT=4*1024*1024
MAX_OBSERVATIONS=6
MAX_BUCKETS=12
MAX_LITERALS=8
MAX_STATES=4096
MAX_UPDATES=6*4096*12
PRODUCER_TIMEOUT=30
TOPOLOGY_FIELDS=("occupied_blocks","leading_uncovered_points","trailing_uncovered_points","internal_uncovered_points",
                 "longest_internal_uncovered_run_points","longest_boundary_uncovered_run_points")
class PinError(ValueError):pass
def require(ok):
    if not ok:raise ValueError("INVALID_OCCUPANCY_TOPOLOGY")
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def _digest(s):require(type(s) is str and len(s)==64 and all(c in "0123456789abcdef" for c in s));return s
def _strict_object(pairs):
    out={}
    for k,v in pairs:
        require(k not in out);out[k]=v
    return out
def _integer(s):
    require(s!="-0" and len(s)<=17);n=int(s);require(abs(n)<=(1<<53)-1);return n
def _no_number(_):raise ValueError("INVALID_OCCUPANCY_TOPOLOGY")
def preflight():
    checked=[]
    for rel,size,pin in PINS:
        p=ROOT/rel
        try:
            if p.is_symlink():raise PinError("DEPENDENCY_MISMATCH")
            with p.open("rb") as f:b=f.read(size+1)
        except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
        if len(b)!=size or sha(b)!=pin:raise PinError("DEPENDENCY_MISMATCH")
        checked.append((rel,b))
    return checked
def _execute(root,entry,q):
    # Entry selected only by the two literal internal paths below, not input.
    require(entry in (D,B))
    p=subprocess.run([sys.executable,"-I","-B",str(root/entry)],input=canon(q),capture_output=True,cwd=root,
                     env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=PRODUCER_TIMEOUT)
    require(p.returncode==0 and not p.stderr and len(p.stdout)<=MAX_OUTPUT+1)
    result=json.loads(p.stdout)
    require(p.stdout==canon(result)+b"\n")
    return result,sha(p.stdout)
def _actual(q,expected):
    # Verify entire literal closure before any activation. Fresh temporary
    # directory contains only same exact reviewed bytes; original nested
    # D and B enforce their own fixed source closures.
    checked=preflight()
    with tempfile.TemporaryDirectory(prefix="l03-topology-") as td:
        root=Path(td)
        for rel,b in checked:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        d,ds=_execute(root,D,q)
        require(ds==expected)
        b,bs=_execute(root,B,q["grid_request"])
    require(d["schema"]=="pocket.lattice.l03.occupancy_spectrum.v1" and b["schema"]=="pocket.lattice.l03.conditional_occupancy_bounds.v1")
    require(d["request_sha256"]==sha(canon(q)) and d["occupancy_bounds_stdout_sha256"]==bs)
    require(d["uncertain_grid_receipt_sha256"]==b["upstream_sha256"]==sha(canon(b["upstream"])))
    return d,b,ds,bs

def _graph(g,a):
    # Independent UTC point construction after actual D/B validates original
    # request, using exact datetime arithmetic (not enclosing intervals).
    start=dt.datetime.strptime(g["start"],"%Y-%m-%dT%H:%M:%SZ")
    end=dt.datetime.strptime(g["end"],"%Y-%m-%dT%H:%M:%SZ")
    step=dt.timedelta(seconds=g["step_seconds"]);points=[];t=start
    while t<end:
        require(len(points)<MAX_BUCKETS);points.append(t)
        if end-t<=step:break
        t+=step
    require(a["expected_buckets"]==len(points) and a["total_observations"]==len(g["observations"]))
    require(a["input_sha256"]==sha(canon(g)))
    require([(j,t.isoformat(timespec="seconds")+"Z") for j,t in enumerate(points)]==[(r["index"],r["grid_timestamp"]) for r in a["buckets"]])
    edges=[];ids=[]
    for row in g["observations"]:
        lo=dt.datetime.strptime(row["earliest"],"%Y-%m-%dT%H:%M:%SZ")
        hi=dt.datetime.strptime(row["end_exclusive"],"%Y-%m-%dT%H:%M:%SZ")
        edges.append([i for i,p in enumerate(points) if lo<=p<hi]);ids.append(row["id"])
    require(ids==[x["id"] for x in a["observations"]] and edges==[x["feasible_bucket_indices"] for x in a["observations"]])
    return len(points),edges
def _states(edges):
    """Independent sequential occupied-mask counting DP, not D subset inversion."""
    states={0:1};updates=0
    for eligible in edges:
        new=defaultdict(int)
        for occupied,n in states.items():
            for point in eligible:
                updates+=1;require(updates<=MAX_UPDATES)
                new[occupied|(1<<point)]+=n
        require(len(new)<=MAX_STATES)
        states=dict(new)
    require(sum(states.values())==math.prod(len(e) for e in edges))
    return states,updates
def _shape(mask,n):
    # Direct ordered index differences. For nonempty occupancy, gaps between
    # adjacent occupied indices are exactly bounded internal uncovered runs.
    points=[j for j in range(n) if mask&(1<<j)]
    if not points:return (0,None,None,0,0,n)
    before=points[0];after=n-1-points[-1]
    internal=[b-a-1 for a,b in zip(points,points[1:]) if b>a+1]
    require(before+after+sum(internal)==n-len(points))
    return (1+len(internal),before,after,sum(internal),max(internal,default=0),max(before,after))
def audit(q):
    require(type(q) is dict and set(q)=={"spectrum_request","spectrum_stdout_sha256","cardinality"})
    require(len(canon(q))<=MAX_INPUT)
    expected=_digest(q["spectrum_stdout_sha256"]);base=q["spectrum_request"]
    require(type(base) is dict and set(base)=={"grid_request","required_bucket_indices","prohibited_bucket_indices"} and len(canon(base))<=MAX_D_INPUT)
    g=base["grid_request"];require(type(g) is dict and type(g.get("observations")) is list and len(g["observations"])<=MAX_OBSERVATIONS)
    k=q["cardinality"];require(type(k) is int and 0<=k<=MAX_OBSERVATIONS)
    d,b,ds,bs=_actual(base,expected)
    n,edges=_graph(g,b["upstream"]);require(n==d["expected_bucket_count"] and len(edges)==d["observation_count"])
    cap=min(n,len(edges));require(k<=cap)
    literals=d["requested_literals"];require(len(literals)<=MAX_LITERALS)
    req_set=set(base["required_bucket_indices"]);pro_set=set(base["prohibited_bucket_indices"])
    require({(x["mode"],x["bucket_index"]) for x in literals}=={("require",j) for j in req_set}|{("prohibit",j) for j in pro_set})
    req_mask=sum(1<<j for j in req_set);pro_mask=sum(1<<j for j in pro_set)
    result=dict(schema="pocket.lattice.l03.occupancy_topology.v1",
        scope="Weighted exact counts of hypothetical full assignments at caller cardinality; ordered UTC grid points, not intervals, actual timestamps, recommendations or probability.",
        input_sha256=sha(canon(q)),spectrum_request_sha256=d["request_sha256"],spectrum_stdout_sha256=ds,occupancy_bounds_stdout_sha256=bs,
        uncertain_grid_receipt_sha256=d["uncertain_grid_receipt_sha256"],expected_bucket_count=n,observation_count=len(edges),
        requested_cardinality=k,requested_literals=literals,fixed_maximum=d["fixed_maximum"],spectrum_classification=d["classification"],
        cardinality_histogram=d["histogram"],actual_timestamp_inferred=False,assignment_selected=False,source_completeness_verified=False)
    if any(not e for e in edges):
        require(d["classification"]=="conditional_model_infeasible" and b["conditional_feasible"] is False)
        require(d["histogram"] is None and d["full_assignment_count"]==0 and d["constrained_assignment_count"] is None)
        return dict(result,classification="conditional_model_infeasible",selected_cardinality_counts=None,topology_distribution=None,dp_transition_updates=0)
    require(b["conditional_feasible"] is True)
    states,updates=_states(edges);I=[0]*(cap+1);J=I.copy();profiles=defaultdict(lambda:[0,0])
    for mask,count in states.items():
        cardinality=mask.bit_count();require(cardinality<=cap and count>0)
        ok=mask&req_mask==req_mask and not mask&pro_mask
        I[cardinality]+=count
        if ok:J[cardinality]+=count
        if cardinality==k:
            shape=_shape(mask,n);profiles[shape][0]+=count
            if ok:profiles[shape][1]+=count
    hist=[dict(cardinality=i,unconstrained_assignments=x,constrained_assignments=y,excluded_assignments=x-y) for i,(x,y) in enumerate(zip(I,J))]
    require(hist==d["histogram"] and sum(I)==d["full_assignment_count"] and sum(J)==d["constrained_assignment_count"])
    support=[i for i,c in enumerate(I) if c];require(bool(support));K=max(support)
    fixed=d["fixed_maximum"]
    require([min(support),K]==b["conditional_distinct_occupancy_bounds"]==[fixed["minimum_occupancy"],fixed["maximum_occupancy"]])
    require(I[K]==fixed["maximum_assignment_count"] and J[K]==fixed["joint_assignment_count"] and sum(I)==fixed["full_assignment_count"])
    require(sum(m.bit_count()==K for m in states)==fixed["maximum_occupied_set_count"])
    require(d["classification"]==("feasible_at_original_maximum" if J[K] else "feasible_only_below_original_maximum" if any(J) else "no_joint_assignment"))
    distribution=[]
    # One fixed cardinality implies None fields occur only in one unique
    # zero-occupancy shape, so deterministic tuple order is well-defined.
    for shape,(all_count,keep_count) in sorted(profiles.items()):
        require(0<=keep_count<=all_count and all_count>0)
        distribution.append(dict(zip(TOPOLOGY_FIELDS,shape),unconstrained_assignments=all_count,
                                 constrained_assignments=keep_count,excluded_assignments=all_count-keep_count))
    require(len(distribution)<=MAX_STATES)
    require(sum(x["unconstrained_assignments"] for x in distribution)==I[k] and sum(x["constrained_assignments"] for x in distribution)==J[k])
    require(sum(x["excluded_assignments"] for x in distribution)==I[k]-J[k])
    return dict(result,classification="available" if J[k] else "no_constrained_assignments" if I[k] else "no_unconstrained_assignments",
                selected_cardinality_counts=dict(unconstrained_assignments=I[k],constrained_assignments=J[k],excluded_assignments=I[k]-J[k]),
                topology_distribution=distribution,dp_transition_updates=updates)

def main():
    try:
        require(not sys.argv[1:])
        raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_strict_object,parse_int=_integer,parse_float=_no_number,parse_constant=_no_number)
        out=canon(audit(q))+b"\n";require(len(out)<=MAX_OUTPUT)
        sys.stdout.buffer.write(out);return 0
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_OCCUPANCY_TOPOLOGY"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
