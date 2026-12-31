"""Count-only exact conditional occupancy spectrum; no choice or actual assignment."""
import datetime as dt,hashlib,json,math,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
MAX_INPUT=262144
MAX_OUTPUT=4*1024*1024
MAX_OBSERVATIONS=6
MAX_BUCKETS=12
MAX_LITERALS=8
PINS=(
    ("portable_lattice/l03/grid_coverage.py",5739,"eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868"),
    ("portable_lattice/l03/uncertain-grid/uncertain_grid.py",5617,"a7e58dac28f4e411748331f876db8c039bb73307838145ab890f5ae6e68f3f22"),
    ("portable_lattice/l03/occupancy-bounds/occupancy_bounds.py",5541,"28dc781e6a041cdeca82c2409ee4d0bace7cbde379a3f8b7199af5f428908c57"),
    ("portable_lattice/l03/joint-occupancy/joint_occupancy.py",9551,"d764856028934969be8ccca5fdbe3b511ffd92d58127d5088e430aae1886cc68"),
)
C="portable_lattice/l03/joint-occupancy/joint_occupancy.py"
B="portable_lattice/l03/occupancy-bounds/occupancy_bounds.py"
class Refused(ValueError):pass
class PinError(ValueError):pass
def require(x):
    if not x:raise Refused("INVALID_OCCUPANCY_SPECTRUM")
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out);out[k]=v
    return out
def integer(s):
    require(s!="-0" and len(s)<=17);n=int(s);require(abs(n)<=(1<<53)-1);return n
def nope(_):raise Refused("INVALID_OCCUPANCY_SPECTRUM")
def preflight():
    files=[]
    for rel,size,d in PINS:
        try:
            with (ROOT/rel).open("rb") as stream:b=stream.read(size+1)
        except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
        if len(b)!=size or sha(b)!=d:raise PinError("DEPENDENCY_MISMATCH")
        files.append((rel,b))
    return files
def execute(root,entry,request):
    p=subprocess.run([sys.executable,"-I","-B",str(root/entry)],input=canon(request),capture_output=True,
                     cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=30)
    require(p.returncode==0 and not p.stderr and len(p.stdout)<=MAX_OUTPUT+1)
    return json.loads(p.stdout),sha(p.stdout)
def both(q):
    buffers=preflight()
    with tempfile.TemporaryDirectory(prefix="l03-spectrum-") as tmp:
        root=Path(tmp)
        for f,b in buffers:
            p=root/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        c,cs=execute(root,C,q)
        b,bs=execute(root,B,q["grid_request"])
    require(c["occupancy_bounds_stdout_sha256"]==bs and c["uncertain_grid_receipt_sha256"]==b["upstream_sha256"]==sha(canon(b["upstream"])))
    require(c["schema"]=="pocket.lattice.l03.joint_occupancy.v1" and b["schema"]=="pocket.lattice.l03.conditional_occupancy_bounds.v1")
    return c,cs,b,bs
def graph(g,a):
    # Independent direct literal UTC point grid reconstruction; upstream has
    # already validated canonical second syntax, step, range, and bounds.
    start=dt.datetime.strptime(g["start"],"%Y-%m-%dT%H:%M:%SZ")
    end=dt.datetime.strptime(g["end"],"%Y-%m-%dT%H:%M:%SZ")
    step=dt.timedelta(seconds=g["step_seconds"])
    pts=[];t=start
    while t<end:
        require(len(pts)<MAX_BUCKETS);pts.append(t)
        if end-t<=step:break
        t+=step
    require(len(pts)==a["expected_buckets"])
    es=[];ids=[]
    for row in g["observations"]:
        lo=dt.datetime.strptime(row["earliest"],"%Y-%m-%dT%H:%M:%SZ")
        hi=dt.datetime.strptime(row["end_exclusive"],"%Y-%m-%dT%H:%M:%SZ")
        ids.append(row["id"]);es.append([i for i,p in enumerate(pts) if lo<=p<hi])
    require(ids==[r["id"] for r in a["observations"]] and es==[r["feasible_bucket_indices"] for r in a["observations"]])
    return len(pts),es
def exact_mask_counts(edges,n):
    """Subset Möbius inversion, independent of C's observation-mask DP.

    F(S) = product of eligible choices in S. Every assignment counted in
    F(S) has a unique exact occupied mask T subset S. Therefore F is the
    subset zeta transform of exact-mask counts. Invert by one subtraction
    per bit and containing mask. Empty product is one (empty assignment).
    """
    masks=[sum(1<<b for b in e) for e in edges]
    exact=[math.prod((s&m).bit_count() for m in masks) for s in range(1<<n)]
    for i in range(n):
        bit=1<<i
        for s in range(1<<n):
            if s&bit:exact[s]-=exact[s^bit]
    require(all(x>=0 for x in exact) and sum(exact)==math.prod(len(es) for es in edges))
    return exact
def summary(counts):
    support=[k for k,c in enumerate(counts) if c]
    return dict(attainable_cardinalities=support,unattainable_cardinalities=[k for k,c in enumerate(counts) if not c],
                interior_gaps=[k for k in range(min(support),max(support)+1) if not counts[k]] if support else [])
def audit(q):
    require(type(q) is dict and set(q)=={"grid_request","required_bucket_indices","prohibited_bucket_indices"} and len(canon(q))<=MAX_INPUT)
    g=q["grid_request"]
    require(type(g) is dict and type(g.get("observations")) is list and len(g["observations"])<=MAX_OBSERVATIONS)
    c,cs,b,bs=both(q)
    a=b["upstream"];n,edges=graph(g,a)
    literals=c["requested_literals"];require(len(literals)<=MAX_LITERALS)
    fixed_keys=("classification","minimum_occupancy","maximum_occupancy","full_assignment_count","maximum_assignment_count",
                "maximum_occupied_set_count","joint_assignment_count","all_individually_attainable_but_jointly_impossible")
    fixed={k:c[k] for k in fixed_keys}
    report=dict(schema="pocket.lattice.l03.occupancy_spectrum.v1",
                scope="Count-only hypothetical full assignments of supplied observations to feasible expected UTC grid points, sharing allowed. Every cardinality is descriptive, no preferred lower occupancy, actual timestamps, probability or source completeness.",
                requested_literals=literals,expected_bucket_count=n,observation_count=len(edges),request_sha256=sha(canon(q)),
                joint_occupancy_stdout_sha256=cs,occupancy_bounds_stdout_sha256=bs,uncertain_grid_receipt_sha256=c["uncertain_grid_receipt_sha256"],
                matching_and_cover_sha256=sha(canon(dict(maximum_matching_certificate=c["maximum_matching_certificate"],minimum_vertex_cover=c["minimum_vertex_cover"]))),
                fixed_maximum=fixed,actual_timestamps_inferred=False,source_completeness_verified=False)
    if any(not es for es in edges):
        require(c["classification"]=="conditional_model_infeasible" and b["conditional_feasible"] is False and c["full_assignment_count"]==0)
        return dict(report,classification="conditional_model_infeasible",histogram=None,unconstrained=None,constrained=None,
                    full_assignment_count=0,constrained_assignment_count=None,eliminated_cardinalities=None)
    require(b["conditional_feasible"] is True)
    exact=exact_mask_counts(edges,n)
    kcap=min(n,len(edges));I=[0]*(kcap+1);J=[0]*(kcap+1)
    req=sum(1<<x["bucket_index"] for x in literals if x["mode"]=="require")
    pro=sum(1<<x["bucket_index"] for x in literals if x["mode"]=="prohibit")
    for mask,count in enumerate(exact):
        if not count:continue
        k=mask.bit_count();require(k<=kcap);I[k]+=count
        if mask&req==req and not mask&pro:J[k]+=count
    u,v=summary(I),summary(J);support=u["attainable_cardinalities"]
    require(bool(support));K=max(support)
    # Preserve actual C maximum semantics; independently compare full totals,
    # both extrema, distinct max masks, constrained max and every marginal.
    require([min(support),K]==b["conditional_distinct_occupancy_bounds"]==[c["minimum_occupancy"],c["maximum_occupancy"]])
    require(K==a["maximum_distinct_coverage"]==c["partial_matching_maximum"] and sum(I)==c["full_assignment_count"] and I[K]==c["maximum_assignment_count"])
    require(c["maximum_occupied_set_count"]==sum(x>0 and s.bit_count()==K for s,x in enumerate(exact)))
    require(J[K]==c["joint_assignment_count"] and c["classification"]==("feasible" if J[K] else "infeasible"))
    for lit,individual in zip(literals,c["individual_constraints"]):
        bit=1<<lit["bucket_index"]
        cnt=sum(x for s,x in enumerate(exact) if s.bit_count()==K and bool(s&bit)==(lit["mode"]=="require"))
        require(individual["assignment_count"]==cnt and individual["mode"]==lit["mode"] and individual["bucket_index"]==lit["bucket_index"])
    hist=[dict(cardinality=k,unconstrained_assignments=i,constrained_assignments=j,excluded_assignments=i-j) for k,(i,j) in enumerate(zip(I,J))]
    require(all(row["excluded_assignments"]>=0 for row in hist))
    status="feasible_at_original_maximum" if J[K] else "feasible_only_below_original_maximum" if any(J) else "no_joint_assignment"
    return dict(report,classification=status,histogram=hist,unconstrained=u,constrained=v,
                full_assignment_count=sum(I),constrained_assignment_count=sum(J),
                eliminated_cardinalities=[k for k,i in enumerate(I) if i and not J[k]])
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=nope,parse_constant=nope)
        out=canon(audit(q))+b"\n";require(len(out)<=MAX_OUTPUT)
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_OCCUPANCY_SPECTRUM"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
