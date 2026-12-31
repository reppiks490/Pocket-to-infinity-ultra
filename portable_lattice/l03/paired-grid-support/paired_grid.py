"""Exact paired hypothetical grid support; no placements or masks emitted."""
from collections import Counter
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[3]
PINS=(
    ("portable_lattice/l03/occupancy-spectrum/spectrum.py",9693,"e460143816cbc10069df03274aef42373260df7ebee90cba308c28518047c55a"),
    ("portable_lattice/l03/joint-occupancy/joint_occupancy.py",9551,"d764856028934969be8ccca5fdbe3b511ffd92d58127d5088e430aae1886cc68"),
    ("portable_lattice/l03/occupancy-bounds/occupancy_bounds.py",5541,"28dc781e6a041cdeca82c2409ee4d0bace7cbde379a3f8b7199af5f428908c57"),
    ("portable_lattice/l03/uncertain-grid/uncertain_grid.py",5617,"a7e58dac28f4e411748331f876db8c039bb73307838145ab890f5ae6e68f3f22"),
    ("portable_lattice/l03/grid_coverage.py",5739,"eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868"),
)
D=PINS[0][0];B=PINS[2][0]
MAX_INPUT=768*1024
MAX_D_INPUT=256*1024
MAX_OUTPUT=1024*1024
MAX_UPSTREAM_OUTPUT=4*1024*1024
MAX_OBSERVATIONS=6
MAX_POINTS=12
MAX_ASSIGNMENTS=12**6
TIMEOUT=30
class PinError(ValueError):pass
def require(x):
    if not x:raise ValueError("INVALID_PAIRED_GRID")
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
def _noninteger(_):raise ValueError("INVALID_PAIRED_GRID")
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
    # Two literal, fixed internal command paths only.
    require(entry in (D,B))
    p=subprocess.run([sys.executable,"-I","-B",str(root/entry)],input=canon(request),capture_output=True,cwd=root,
                     env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=TIMEOUT)
    require(p.returncode==0 and not p.stderr and len(p.stdout)<=MAX_UPSTREAM_OUTPUT+1)
    result=json.loads(p.stdout);require(p.stdout==canon(result)+b"\n")
    return result,sha(p.stdout)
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


def _request(side):
    require(type(side) is dict and set(side)=={"spectrum_request","spectrum_stdout_sha256"})
    q=side["spectrum_request"]
    require(type(q) is dict and set(q)=={"grid_request","required_bucket_indices","prohibited_bucket_indices"} and len(canon(q))<=MAX_D_INPUT)
    g=q["grid_request"]
    require(type(g) is dict and set(g)=={"start","end","step_seconds","observations"} and type(g["observations"]) is list and len(g["observations"])<=MAX_OBSERVATIONS)
    return q,_digest(side["spectrum_stdout_sha256"])

def _actual(root,q,expected):
    d,ds=_execute(root,D,q);require(ds==expected)
    b,bs=_execute(root,B,q["grid_request"])
    require(d["schema"]=="pocket.lattice.l03.occupancy_spectrum.v1" and b["schema"]=="pocket.lattice.l03.conditional_occupancy_bounds.v1")
    require(d["request_sha256"]==sha(canon(q)) and d["occupancy_bounds_stdout_sha256"]==bs)
    require(d["uncertain_grid_receipt_sha256"]==b["upstream_sha256"]==sha(canon(b["upstream"])))
    n,edges=_graph(q["grid_request"],b["upstream"])
    require(n==d["expected_bucket_count"] and len(edges)==d["observation_count"] and len(edges)<=MAX_OBSERVATIONS)
    req=set(q["required_bucket_indices"]);pro=set(q["prohibited_bucket_indices"])
    require({(x["mode"],x["bucket_index"]) for x in d["requested_literals"]}=={("require",j) for j in req}|{("prohibit",j) for j in pro})
    return d,b,ds,bs,n,edges,sum(1<<j for j in req),sum(1<<j for j in pro)

def _dp(edges,n):
    # Each stage adds one explicit labeled observation. A tuple contributes
    # to exactly one occupied-mask state; equal masks retain integer weights.
    states=Counter({0:1});total=1
    for edge in edges:
        require(len(edge)==len(set(edge)) and all(0<=j<n for j in edge))
        out=Counter()
        for mask,count in states.items():
            for j in edge:out[mask|(1<<j)]+=count
        total*=len(edge);require(total<=MAX_ASSIGNMENTS and len(out)<=1<<n and sum(out.values())==total)
        states=out
    return states

def _eligible(mask,required,prohibited):
    return mask&required==required and not mask&prohibited

def _side(actual,k):
    d,b,ds,bs,n,edges,mr,mp=actual
    row=dict(spectrum_stdout_sha256=ds,occupancy_bounds_stdout_sha256=bs,
             uncertain_grid_receipt_sha256=d["uncertain_grid_receipt_sha256"],
             spectrum_classification=d["classification"],model_feasible=b["conditional_feasible"],
             selected_cardinality_counts=None,occupied_set_count=None)
    if any(not e for e in edges):
        require(b["conditional_feasible"] is False and d["classification"]=="conditional_model_infeasible" and d["histogram"] is None and d["full_assignment_count"]==0 and d["constrained_assignment_count"] is None)
        return row,None
    require(b["conditional_feasible"] is True)
    states=_dp(edges,n);cap=min(n,len(edges));I=[0]*(cap+1);J=I.copy()
    selected={}
    for mask,w in states.items():
        j=mask.bit_count();require(0<=j<=cap and w>0);I[j]+=w
        if _eligible(mask,mr,mp):
            J[j]+=w
            if j==k:selected[mask]=w
    hist=[dict(cardinality=i,unconstrained_assignments=a,constrained_assignments=c,excluded_assignments=a-c) for i,(a,c) in enumerate(zip(I,J))]
    require(hist==d["histogram"] and sum(I)==d["full_assignment_count"]==math.prod(len(e) for e in edges) and sum(J)==d["constrained_assignment_count"])
    support=[i for i,w in enumerate(I) if w];require(bool(support));K=max(support);f=d["fixed_maximum"]
    require([min(support),K]==b["conditional_distinct_occupancy_bounds"]==[f["minimum_occupancy"],f["maximum_occupancy"]])
    require(I[K]==f["maximum_assignment_count"] and J[K]==f["joint_assignment_count"] and sum(I)==f["full_assignment_count"])
    require(sum(m.bit_count()==K for m in states)==f["maximum_occupied_set_count"])
    require(sum(selected.values())==J[k])
    row.update(selected_cardinality_counts=hist[k],occupied_set_count=len(selected))
    return row,selected

def audit(req):
    require(type(req) is dict and set(req)=={"old","new","cardinality"} and len(canon(req))<=MAX_INPUT)
    k=req["cardinality"];require(type(k) is int and 0<=k<=MAX_OBSERVATIONS)
    a,ad=_request(req["old"]);b,bd=_request(req["new"])
    ga=a["grid_request"];gb=b["grid_request"]
    require(all(type(ga[x]) is type(gb[x]) and ga[x]==gb[x] for x in ("start","end","step_seconds")))
    # Explicit exact order/identity only; no record or semantic matching.
    ids=[r["id"] for r in ga["observations"]];require(ids==[r["id"] for r in gb["observations"]])
    saved=_pins()
    with tempfile.TemporaryDirectory(prefix="l03-paired-grid-") as td:
        root=Path(td)
        for f,buff in saved:
            p=root/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(buff)
        x=_actual(root,a,ad);y=_actual(root,b,bd)
    n=x[4];require(n==y[4] and len(x[5])==len(y[5])==len(ids) and 0<=k<=min(n,len(ids)))
    old,X=_side(x,k);new,Y=_side(y,k)
    result=dict(schema="pocket.lattice.l03.paired_grid_support.v1",input_sha256=sha(canon(req)),
        scope="Two explicit hypothetical grid scenarios with exactly identical ordered labeled roster and grid. Count occupied-set and labeled-assignment compatibility, not actual placement, inferred identity, probability, continuous duration, source truth or completeness.",
        expected_bucket_count=n,observation_count=len(ids),requested_cardinality=k,
        grid_sha256=sha(canon({j:ga[j] for j in ("start","end","step_seconds")})),
        ordered_roster_sha256=sha(canon(ids)),old=old,new=new,actual_assignment_selected=False,actual_timestamp_inferred=False)
    if X is None or Y is None:
        return dict(result,classification="conditional_model_infeasible",paired=None)
    # A labeled tuple belongs to both models iff every coordinate belongs to
    # both corresponding edge lists, and its occupied mask satisfies both
    # literal conjunctions. Do not confuse this with mask-set intersection.
    intersect=[sorted(set(e)&set(f)) for e,f in zip(x[5],y[5])]
    Z={m:w for m,w in _dp(intersect,n).items() if m.bit_count()==k and _eligible(m,x[6]|y[6],x[7]|y[7])}
    common=X.keys()&Y.keys();require(Z.keys()<=common)
    require(all(w<=min(X[m],Y[m]) for m,w in Z.items()))
    sx,sy,sz=sum(X.values()),sum(Y.values()),sum(Z.values())
    wx=sum(X[m] for m in common);wy=sum(Y[m] for m in common)
    require(sz<=min(wx,wy) and wx<=sx and wy<=sy and len(common)<=min(len(X),len(Y)))
    paired=dict(common_occupied_sets=len(common),old_only_occupied_sets=len(X.keys()-Y.keys()),new_only_occupied_sets=len(Y.keys()-X.keys()),
        old_assignments_on_common_sets=wx,new_assignments_on_common_sets=wy,common_labeled_assignments=sz,
        old_only_labeled_assignments=sx-sz,new_only_labeled_assignments=sy-sz,
        old_occupied_sets=len(X),new_occupied_sets=len(Y),old_labeled_assignments=sx,new_labeled_assignments=sy,
        occupied_sets_supporting_common_labeled_assignments=len(Z))
    require(len(common)+paired["old_only_occupied_sets"]==len(X) and len(common)+paired["new_only_occupied_sets"]==len(Y))
    return dict(result,classification="available",paired=paired)

def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_strict,parse_int=_integer,parse_float=_noninteger,parse_constant=_noninteger)
        out=canon(audit(q))+b"\n";require(len(out)<=MAX_OUTPUT)
        sys.stdout.buffer.write(out);return 0
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_PAIRED_GRID"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
