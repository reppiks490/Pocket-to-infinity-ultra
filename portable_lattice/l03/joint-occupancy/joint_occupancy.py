"""Exact joint literals at the unconstrained maximum conditional grid occupancy."""
import hashlib,json,os,subprocess,sys,tempfile,itertools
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
)
ENTRY="portable_lattice/l03/occupancy-bounds/occupancy_bounds.py"
class Refused(ValueError):pass
class PinError(ValueError):pass
def need(x):
    if not x:raise Refused("INVALID_JOINT_OCCUPANCY")
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    out={}
    for k,v in pairs:
        need(k not in out);out[k]=v
    return out
def integer(s):
    need(len(s)<=17 and s!="-0")
    x=int(s);need(abs(x)<=(1<<53)-1);return x
def other(_):raise Refused("INVALID_JOINT_OCCUPANCY")
def pinned():
    out=[]
    for rel,size,digest in PINS:
        try:
            with (ROOT/rel).open("rb") as f:b=f.read(size+1)
        except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
        if len(b)!=size or sha(b)!=digest:raise PinError("DEPENDENCY_MISMATCH")
        out.append((rel,b))
    return out
def upstream(grid):
    data=pinned()
    with tempfile.TemporaryDirectory(prefix="l03-joint-") as td:
        for rel,b in data:
            p=Path(td)/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        r=subprocess.run([sys.executable,"-I","-B",str(Path(td)/ENTRY)],input=canonical(grid),
                         capture_output=True,cwd=td,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=30)
    need(r.returncode==0 and not r.stderr and len(r.stdout)<=MAX_OUTPUT)
    return json.loads(r.stdout),sha(r.stdout)
def parse_literals(request,n):
    lists=[request["required_bucket_indices"],request["prohibited_bucket_indices"]]
    need(all(type(x) is list for x in lists) and sum(map(len,lists))<=MAX_LITERALS)
    need(all(type(x) is int and 0<=x<n for row in lists for x in row))
    merged=lists[0]+lists[1];need(len(set(merged))==len(merged))
    return [dict(mode=mode,bucket_index=i) for mode,row in zip(("require","prohibit"),lists) for i in sorted(row)]
def occupancy_states(edges):
    # DP state is exact set of occupied bucket indices; counts are full assignments
    # of each ordered observation, not probabilities nor distinct mask counts.
    states={0:(1,())}
    for es in edges:
        next_states={}
        for mask,(count,chosen) in states.items():
            for bucket in es:
                n=mask|(1<<bucket);candidate=chosen+(bucket,)
                old_count,old_choice=next_states.get(n,(0,candidate))
                next_states[n]=(old_count+count,min(candidate,old_choice))
        states=next_states
        if len(states)>1<<MAX_BUCKETS:raise RuntimeError("occupancy state bound")
    return states
def witness(ids,choice):
    if choice is None:return None
    return dict(hypothetical_assignment=[dict(observation_id=i,bucket_index=b) for i,b in zip(ids,choice)],
                occupied_bucket_indices=sorted(set(choice)))
def satisfaction_counts(opt,literals):
    # Aggregate by literal-satisfaction mask, then all its submasks.
    # Each full assignment contributes precisely once to every satisfied subset.
    size=1<<len(literals);counts=[0]*size;examples=[None]*size
    for occupied,(weight,choice) in opt.items():
        mask=0
        for i,c in enumerate(literals):
            present=bool(occupied&(1<<c["bucket_index"]))
            if present==(c["mode"]=="require"):mask|=1<<i
        sub=mask
        while True:
            counts[sub]+=weight
            if examples[sub] is None or choice<examples[sub]:examples[sub]=choice
            if sub==0:break
            sub=(sub-1)&mask
    return counts,examples
def proof_check(A,ids,edges,n):
    K=A["maximum_distinct_coverage"];match=A["maximum_matching_witness"]
    byid=dict(zip(ids,edges));left=[x["observation_id"] for x in match];right=[x["bucket_index"] for x in match]
    cover=A["minimum_vertex_cover"];L=cover["observation_ids"];R=cover["bucket_indices"]
    need(len(match)==K==len(set(left))==len(set(right)) and all(i in byid and b in byid[i] for i,b in zip(left,right)))
    need(len(L)+len(R)==cover["size"]==K and len(set(L))==len(L) and len(set(R))==len(R) and set(L)<=set(ids) and all(type(x) is int and 0<=x<n for x in R))
    need(all(i in L or b in R for i,es in byid.items() for b in es))
    return K
def audit(request):
    need(type(request) is dict and set(request)=={"grid_request","required_bucket_indices","prohibited_bucket_indices"} and len(canonical(request))<=MAX_INPUT)
    g=request["grid_request"]
    need(type(g) is dict and type(g.get("observations")) is list and len(g["observations"])<=MAX_OBSERVATIONS)
    B,receipt=upstream(g);A=B["upstream"];n=A["expected_buckets"]
    need(B["schema"]=="pocket.lattice.l03.conditional_occupancy_bounds.v1" and A["schema"]=="pocket.lattice.l03.uncertain_grid.v1" and 0<=n<=MAX_BUCKETS)
    need(B["upstream_sha256"]==sha(canonical(A)))
    literals=parse_literals(request,n)
    ids=[r["id"] for r in A["observations"]];edges=[r["feasible_bucket_indices"] for r in A["observations"]]
    K=proof_check(A,ids,edges,n)
    result=dict(schema="pocket.lattice.l03.joint_occupancy.v1",scope="Hypothetical full assignments of every supplied observation to feasible expected grid points, sharing allowed; fixed unconstrained maximum distinct occupancy, not observed or inferred timestamps or probabilities.",actual_timestamps_inferred=False,source_completeness_verified=False,
        request_sha256=sha(canonical(request)),occupancy_bounds_stdout_sha256=receipt,uncertain_grid_receipt_sha256=B["upstream_sha256"],
        requested_literals=literals,expected_bucket_count=n,observation_count=len(ids),partial_matching_maximum=K,
        maximum_matching_certificate=A["maximum_matching_witness"],minimum_vertex_cover=A["minimum_vertex_cover"])
    empty=[i for i,es in zip(ids,edges) if not es]
    if empty:
        need(B["conditional_feasible"] is False and B["conditional_distinct_occupancy_bounds"] is None and B["empty_feasible_observation_ids"]==empty)
        return dict(result,classification="conditional_model_infeasible",empty_feasible_observation_ids=empty,minimum_occupancy=None,maximum_occupancy=None,full_assignment_count=0,maximum_assignment_count=None,maximum_occupied_set_count=None,joint_assignment_count=None,joint_witness=None,individual_constraints=None,minimal_incompatibilities=None,all_individually_attainable_but_jointly_impossible=None)
    need(B["conditional_feasible"] is True and not B["empty_feasible_observation_ids"])
    states=occupancy_states(edges)
    lo=min(m.bit_count() for m in states);hi=max(m.bit_count() for m in states)
    if [lo,hi]!=B["conditional_distinct_occupancy_bounds"] or hi!=K:raise RuntimeError("upstream occupancy invariant")
    opt={m:v for m,v in states.items() if m.bit_count()==K}
    count,ex=satisfaction_counts(opt,literals);full=(1<<len(literals))-1
    assignment_count=sum(v[0] for v in states.values())
    product=1
    for es in edges:product*=len(es)
    if assignment_count!=product or count[0]!=sum(v[0] for v in opt.values()):raise RuntimeError("assignment count invariant")
    individuals=[dict(c,assignment_count=count[1<<i],witness=witness(ids,ex[1<<i])) for i,c in enumerate(literals)]
    cores=[]
    for k in range(1,len(literals)+1):
        for inds in itertools.combinations(range(len(literals)),k):
            m=sum(1<<i for i in inds)
            if count[m]==0 and all(count[m^(1<<i)]>0 for i in inds):
                cores.append(dict(constraints=[literals[i] for i in inds],joint_assignment_count=0,
                    drop_one=[dict(removed=literals[i],assignment_count=count[m^(1<<i)],witness=witness(ids,ex[m^(1<<i)])) for i in inds]))
    result.update(classification="feasible" if count[full] else "infeasible",empty_feasible_observation_ids=[],
        minimum_occupancy=lo,maximum_occupancy=K,full_assignment_count=assignment_count,maximum_assignment_count=count[0],
        maximum_occupied_set_count=len(opt),joint_assignment_count=count[full],joint_witness=witness(ids,ex[full]),
        individual_constraints=individuals,minimal_incompatibilities=cores,
        all_individually_attainable_but_jointly_impossible=bool(not count[full] and all(x["assignment_count"] for x in individuals)))
    need(len(canonical(result))+1<=MAX_OUTPUT)
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=other,parse_constant=other)
        out=canonical(audit(q))+b"\n"
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_JOINT_OCCUPANCY"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
