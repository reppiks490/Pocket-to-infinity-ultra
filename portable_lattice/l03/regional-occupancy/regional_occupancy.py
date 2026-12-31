"""Exact hypothetical full-assignment regional occupied-point joint counts."""
from collections import Counter, defaultdict
from itertools import product, groupby
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unicodedata

ROOT=Path(__file__).resolve().parents[3]
PINS=(
    ("portable_lattice/l03/occupancy-topology/topology.py",11780,"c25041a00ddb0118172b56e51f6d9611a547b0f858050f154327f89eee492aa8"),
    ("portable_lattice/l03/occupancy-spectrum/spectrum.py",9693,"e460143816cbc10069df03274aef42373260df7ebee90cba308c28518047c55a"),
    ("portable_lattice/l03/joint-occupancy/joint_occupancy.py",9551,"d764856028934969be8ccca5fdbe3b511ffd92d58127d5088e430aae1886cc68"),
    ("portable_lattice/l03/occupancy-bounds/occupancy_bounds.py",5541,"28dc781e6a041cdeca82c2409ee4d0bace7cbde379a3f8b7199af5f428908c57"),
    ("portable_lattice/l03/uncertain-grid/uncertain_grid.py",5617,"a7e58dac28f4e411748331f876db8c039bb73307838145ab890f5ae6e68f3f22"),
    ("portable_lattice/l03/grid_coverage.py",5739,"eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868"),
)
E=PINS[0][0];D=PINS[1][0];B=PINS[3][0]
MAX_INPUT=768*1024
MAX_E_INPUT=512*1024
MAX_OUTPUT=4*1024*1024
MAX_OBSERVATIONS=6
MAX_POINTS=12
MAX_ASSIGNMENTS=12**6
MAX_TUPLES=432
TIMEOUT=30
TOPOLOGY_FIELDS=("occupied_blocks","leading_uncovered_points","trailing_uncovered_points","internal_uncovered_points","longest_internal_uncovered_run_points","longest_boundary_uncovered_run_points")
class PinError(ValueError):pass
def require(x):
    if not x:raise ValueError("INVALID_REGIONAL_OCCUPANCY")
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def _digest(s):require(type(s) is str and len(s)==64 and all(c in "0123456789abcdef" for c in s));return s
def _strict(pairs):
    out={}
    for k,v in pairs:
        require(k not in out);out[k]=v
    return out
def _integer(s):
    require(s!="-0" and len(s)<=17);v=int(s);require(abs(v)<=(1<<53)-1);return v
def _noninteger(_):raise ValueError("INVALID_REGIONAL_OCCUPANCY")
def _pins():
    saved=[]
    for rel,size,pin in PINS:
        p=ROOT/rel
        try:
            if p.is_symlink():raise PinError("DEPENDENCY_MISMATCH")
            with p.open("rb") as f:b=f.read(size+1)
        except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
        if len(b)!=size or sha(b)!=pin:raise PinError("DEPENDENCY_MISMATCH")
        saved.append((rel,b))
    return saved
def _execute(root,entry,request):
    # Three literal, fixed internal command paths only.
    require(entry in (E,D,B))
    p=subprocess.run([sys.executable,"-I","-B",str(root/entry)],input=canon(request),capture_output=True,cwd=root,
                     env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=TIMEOUT)
    require(p.returncode==0 and not p.stderr and len(p.stdout)<=MAX_OUTPUT+1)
    result=json.loads(p.stdout);require(p.stdout==canon(result)+b"\n")
    return result,sha(p.stdout)
def _actual(q,expected):
    # Whole literal closure verified before activation; nested E/D/B fixed
    # source loaders independently verify their respective exact closures.
    saved=_pins()
    with tempfile.TemporaryDirectory(prefix="l03-regional-occupancy-") as td:
        root=Path(td)
        for f,b in saved:
            p=root/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        e,es=_execute(root,E,q);require(es==expected)
        d,ds=_execute(root,D,q["spectrum_request"]);require(ds==q["spectrum_stdout_sha256"]==e["spectrum_stdout_sha256"])
        b,bs=_execute(root,B,q["spectrum_request"]["grid_request"])
    require(e["schema"]=="pocket.lattice.l03.occupancy_topology.v1" and d["schema"]=="pocket.lattice.l03.occupancy_spectrum.v1")
    require(b["schema"]=="pocket.lattice.l03.conditional_occupancy_bounds.v1")
    require(e["input_sha256"]==sha(canon(q)) and e["spectrum_request_sha256"]==d["request_sha256"]==sha(canon(q["spectrum_request"])))
    require(e["occupancy_bounds_stdout_sha256"]==d["occupancy_bounds_stdout_sha256"]==bs)
    require(e["uncertain_grid_receipt_sha256"]==d["uncertain_grid_receipt_sha256"]==b["upstream_sha256"]==sha(canon(b["upstream"])))
    require(e["cardinality_histogram"]==d["histogram"] and e["fixed_maximum"]==d["fixed_maximum"] and e["spectrum_classification"]==d["classification"])
    return e,d,b,es,ds,bs

def _graph(g,a):
    start=dt.datetime.strptime(g["start"],"%Y-%m-%dT%H:%M:%SZ")
    end=dt.datetime.strptime(g["end"],"%Y-%m-%dT%H:%M:%SZ");step=dt.timedelta(seconds=g["step_seconds"])
    points=[];t=start
    while t<end:
        require(len(points)<MAX_POINTS);points.append(t)
        if end-t<=step:break
        t+=step
    require(a["expected_buckets"]==len(points) and a["total_observations"]==len(g["observations"]))
    require(a["input_sha256"]==sha(canon(g)))
    require([(i,p.isoformat(timespec="seconds")+"Z") for i,p in enumerate(points)]==[(x["index"],x["grid_timestamp"]) for x in a["buckets"]])
    ids=[];edges=[]
    for r in g["observations"]:
        lo=dt.datetime.strptime(r["earliest"],"%Y-%m-%dT%H:%M:%SZ")
        hi=dt.datetime.strptime(r["end_exclusive"],"%Y-%m-%dT%H:%M:%SZ")
        ids.append(r["id"]);edges.append([i for i,p in enumerate(points) if lo<=p<hi])
    require(ids==[r["id"] for r in a["observations"]] and edges==[r["feasible_bucket_indices"] for r in a["observations"]])
    return len(points),edges

def _window_shape(raw):
    require(type(raw) is list and 2<=len(raw)<=4)
    names=set()
    for w in raw:
        require(type(w) is dict and set(w)=={"window_id","start_index","end_index_exclusive"})
        name=w["window_id"];require(type(name) is str and bool(name.strip()) and len(name.encode("utf-8","strict"))<=128 and name not in names)
        require(not any(unicodedata.category(c) in ("Cc","Cf","Cs","Zl","Zp") for c in name));names.add(name)
        a,b=w["start_index"],w["end_index_exclusive"];require(type(a) is int and type(b) is int and 0<=a<b<=MAX_POINTS)
    # Even before exact grid validation, reject any overlap.
    ordered=sorted((w["start_index"],w["end_index_exclusive"]) for w in raw)
    require(all(a[1]<=b[0] for a,b in zip(ordered,ordered[1:])))
def _windows(raw,n):
    _window_shape(raw);union=0;masks=[];widths=[]
    for w in raw:
        a,b=w["start_index"],w["end_index_exclusive"];require(b<=n)
        m=((1<<b)-1)^((1<<a)-1);require(not m&union)
        masks.append(m);widths.append(b-a);union|=m
    outside=((1<<n)-1)^union;masks.append(outside);widths.append(outside.bit_count())
    require(sum(widths)==n and math.prod(w+1 for w in widths)<=MAX_TUPLES)
    return masks,widths

def _enumerate(edges):
    # Third independent counting route: directly enumerate each labeled
    # observation's full Cartesian point choice, fold the occupied bits.
    # Unlike D Möbius and E's sequential mask DP. Fixed maximum 12^6.
    expected=math.prod(len(e) for e in edges);require(expected<=MAX_ASSIGNMENTS)
    states=Counter();bits=[[1<<i for i in e] for e in edges];count=0
    for chosen in product(*bits):
        mask=0
        for bit in chosen:mask|=bit
        states[mask]+=1;count+=1
    require(count==expected==sum(states.values()))
    return states,count
def _shape(mask,n):
    # Independent group-by adjacency of occupied/unoccupied grid points to
    # cross-check E's direct adjacent-occupied index-gap implementation.
    if not mask:return (0,None,None,0,0,n)
    runs=[(v,len(list(items))) for v,items in groupby(bool(mask&(1<<j)) for j in range(n))]
    leading=runs[0][1] if not runs[0][0] else 0;trailing=runs[-1][1] if not runs[-1][0] else 0
    internal=[size for occupied,size in runs[1:-1] if not occupied]
    require(leading+trailing+sum(internal)==n-mask.bit_count())
    return (sum(v for v,size in runs),leading,trailing,sum(internal),max(internal,default=0),max(leading,trailing))
def _marginal(vectors,widths,k):
    marginal=[];supports=[[],[]]
    for i,w in enumerate(widths):
        all_counts=Counter();keep_counts=Counter()
        for v,(a,b) in vectors.items():
            all_counts[v[i]]+=a;keep_counts[v[i]]+=b
        us=[j for j in range(min(w,k)+1) if all_counts[j]]
        cs=[j for j in range(min(w,k)+1) if keep_counts[j]]
        supports[0].append(us);supports[1].append(cs)
        row=dict(region_point_count=w,unconstrained_support=us,constrained_support=cs,
                 unconstrained_bounds=[min(us),max(us)] if us else None,constrained_bounds=[min(cs),max(cs)] if cs else None,
                 count_distribution=[dict(occupied_points=j,unconstrained_assignments=all_counts[j],constrained_assignments=keep_counts[j],
                                          excluded_assignments=all_counts[j]-keep_counts[j]) for j in range(min(w,k)+1)])
        require(sum(all_counts.values())==sum(v[0] for v in vectors.values()) and sum(keep_counts.values())==sum(v[1] for v in vectors.values()))
        marginal.append(row)
    impossible={}
    for lane,key in enumerate(("unconstrained","constrained")):
        require(math.prod(map(len,supports[lane]))<=MAX_TUPLES)
        impossible[key]=[list(v) for v in product(*supports[lane]) if sum(v)==k and (v not in vectors or not vectors[v][lane])]
    return marginal,impossible

def audit(req):
    require(type(req) is dict and set(req)=={"topology_request","topology_stdout_sha256","windows"} and len(canon(req))<=MAX_INPUT)
    _window_shape(req["windows"])
    q=req["topology_request"];require(type(q) is dict and set(q)=={"spectrum_request","spectrum_stdout_sha256","cardinality"} and len(canon(q))<=MAX_E_INPUT)
    expected=_digest(req["topology_stdout_sha256"])
    e,d,b,es,ds,bs=_actual(q,expected)
    g=q["spectrum_request"]["grid_request"];n,edges=_graph(g,b["upstream"]);k=q["cardinality"]
    require(n==e["expected_bucket_count"]==d["expected_bucket_count"] and len(edges)==e["observation_count"]==d["observation_count"] and len(edges)<=MAX_OBSERVATIONS)
    require(type(k) is int and k==e["requested_cardinality"] and 0<=k<=min(n,len(edges)))
    masks,widths=_windows(req["windows"],n)
    result=dict(schema="pocket.lattice.l03.regional_occupancy.v1",
        scope="Exact weighted hypothetical full assignments at caller cardinality over disjoint grid-index regions and outside points. Not durations, actual coverage, selected assignment or probability.",
        input_sha256=sha(canon(req)),topology_stdout_sha256=es,spectrum_stdout_sha256=ds,occupancy_bounds_stdout_sha256=bs,
        uncertain_grid_receipt_sha256=e["uncertain_grid_receipt_sha256"],requested_cardinality=k,requested_literals=e["requested_literals"],
        expected_bucket_count=n,observation_count=len(edges),windows=req["windows"],outside_point_count=widths[-1],
        count_vector_order=[dict(kind="window",window_id=w["window_id"]) for w in req["windows"]]+[dict(kind="outside_nominated")],
        fixed_maximum=d["fixed_maximum"],cardinality_histogram=d["histogram"],
        global_topology_distribution_sha256=sha(canon(e["topology_distribution"])),
        selected_cardinality_counts=e["selected_cardinality_counts"],assignment_selected=False,actual_timestamp_inferred=False)
    if any(not edge for edge in edges):
        require(e["classification"]==d["classification"]=="conditional_model_infeasible" and b["conditional_feasible"] is False)
        require(d["histogram"] is None and d["full_assignment_count"]==0 and d["constrained_assignment_count"] is None)
        require(e["topology_distribution"] is None and e["selected_cardinality_counts"] is None)
        return dict(result,classification="conditional_model_infeasible",joint_vectors=None,marginal_support=None,
                    marginal_compatible_but_jointly_impossible=None,enumerated_full_assignment_count=0)
    require(b["conditional_feasible"] is True)
    states,count=_enumerate(edges);cap=min(n,len(edges));I=[0]*(cap+1);J=I.copy()
    vectors=defaultdict(lambda:[0,0]);topology=defaultdict(lambda:[0,0])
    reqs=set(q["spectrum_request"]["required_bucket_indices"]);pros=set(q["spectrum_request"]["prohibited_bucket_indices"])
    require({(x["mode"],x["bucket_index"]) for x in d["requested_literals"]}=={("require",j) for j in reqs}|{("prohibit",j) for j in pros})
    mr=sum(1<<j for j in reqs);mp=sum(1<<j for j in pros)
    for occupied,weight in states.items():
        cardinality=occupied.bit_count();require(cardinality<=cap and weight>0)
        ok=(occupied&mr==mr and not occupied&mp)
        I[cardinality]+=weight
        if ok:J[cardinality]+=weight
        if cardinality!=k:continue
        vector=tuple((occupied&m).bit_count() for m in masks);require(sum(vector)==k)
        shape=_shape(occupied,n)
        vectors[vector][0]+=weight;topology[shape][0]+=weight
        if ok:vectors[vector][1]+=weight;topology[shape][1]+=weight
    hist=[dict(cardinality=i,unconstrained_assignments=a,constrained_assignments=b,excluded_assignments=a-b) for i,(a,b) in enumerate(zip(I,J))]
    require(hist==d["histogram"]==e["cardinality_histogram"] and count==sum(I)==d["full_assignment_count"] and sum(J)==d["constrained_assignment_count"])
    support=[i for i,v in enumerate(I) if v];require(bool(support));K=max(support);fixed=d["fixed_maximum"]
    require([min(support),K]==b["conditional_distinct_occupancy_bounds"]==[fixed["minimum_occupancy"],fixed["maximum_occupancy"]])
    require(I[K]==fixed["maximum_assignment_count"] and J[K]==fixed["joint_assignment_count"] and sum(I)==fixed["full_assignment_count"])
    require(sum(m.bit_count()==K for m in states)==fixed["maximum_occupied_set_count"])
    profiles=[dict(zip(TOPOLOGY_FIELDS,s),unconstrained_assignments=a,constrained_assignments=b,excluded_assignments=a-b) for s,(a,b) in sorted(topology.items())]
    require(profiles==e["topology_distribution"])
    selected=dict(unconstrained_assignments=I[k],constrained_assignments=J[k],excluded_assignments=I[k]-J[k])
    require(selected==e["selected_cardinality_counts"])
    require(len(vectors)<=MAX_TUPLES and sum(v[0] for v in vectors.values())==I[k] and sum(v[1] for v in vectors.values())==J[k])
    marginal,impossible=_marginal(vectors,widths,k)
    distribution=[dict(occupied_point_counts=list(v),unconstrained_assignments=a,constrained_assignments=b,excluded_assignments=a-b) for v,(a,b) in sorted(vectors.items())]
    require(all(sum(x["occupied_point_counts"])==k and 0<=x["constrained_assignments"]<=x["unconstrained_assignments"] for x in distribution))
    classification="available" if J[k] else "no_constrained_assignments" if I[k] else "no_unconstrained_assignments"
    require(classification==e["classification"])
    result.update(classification=classification,joint_vectors=distribution,marginal_support=marginal,
                  marginal_compatible_but_jointly_impossible=impossible,enumerated_full_assignment_count=count)
    require(len(canon(result))+1<=MAX_OUTPUT)
    return result
def main():
    try:
        require(not sys.argv[1:])
        raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_strict,parse_int=_integer,parse_float=_noninteger,parse_constant=_noninteger)
        out=canon(audit(q))+b"\n";require(len(out)<=MAX_OUTPUT)
        sys.stdout.buffer.write(out);return 0
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_REGIONAL_OCCUPANCY"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
