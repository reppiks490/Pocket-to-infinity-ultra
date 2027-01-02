"""Conserved paired hypothetical proposal delta, no vector or allocation returned."""
import hashlib,json,math,re,subprocess,sys
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l08/explicit-mass-membership/membership.py",7703,"c94cc8a6f23674e2681667b61c33c5069e8c03520602394aaba18879f061607e"),
("portable_lattice/l08/grouped-target-constraints/grouped_constraints.py",7817,"2096a314c90c18dfb8ad91aab0c20d2cf2d1e4b7fc80d5287020fbac93231739"),
("portable_lattice/l08/crosswalk.py",6323,"c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee"),
("portable_lattice/l08/common-mass/common_mass.py",8339,"721b6ff4fb3832d0e6e8e8e6d3fba18dc77ace8814144a451e657000fc50451f"),
("portable_lattice/l08/reverse-mass-bounds/reverse_mass_bounds.py",7688,"0385bfdbf03aa3c24993423b1d0f323fda0a81c5553d96aee1ce79eafad622c7"),
("portable_lattice/l08/target-interval-reconciliation/interval_reconciliation.py",8107,"803073ddfddcce88c4fd8629c99efe115b4642cc6fdda16b2270184eade14681"))
MAX_INPUT=524288+8192
MAX_OUTPUT=262144
MAX=(1<<63)-1
SIDES=("before","after")
class PinError(ValueError):pass
def require(x):
    if not x:raise ValueError("INVALID_PAIRED_MASS_CANCELLATION")
def exact(v,ks):require(type(v) is dict and set(v)==set(ks))
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def pin(v):return type(v) is str and re.fullmatch("[0-9a-f]{64}",v) is not None
def pins():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        if p.is_symlink():raise PinError("DEPENDENCY_MISMATCH")
        try:
            with p.open("rb") as f:b=f.read(n+1)
        except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
        if len(b)!=n or hashlib.sha256(b).hexdigest()!=h:raise PinError("DEPENDENCY_MISMATCH")
        out.append((p,b))
    return out
def load_b():
    p,b=pins()[0];B=ModuleType("_l08_exact_B");B.__file__=str(p)
    exec(compile(b,str(p),"exec",dont_inherit=True),B.__dict__)
    return B
def key(x):
    t=type(x);require(t in (bool,int,float,str))
    if t is float:require(math.isfinite(x) and not(x==0 and math.copysign(1,x)<0))
    if t is int:require(x.bit_length()<=2048)
    if t is str:require(len(x.encode("utf-8","strict"))<=512)
    # Explicit type discriminator precedes equality; True/1/1.0/"1"
    # are not interchangeable. This independent identity has no inference.
    return t.__name__,x
def model(q):
    g=q["interval_request"];c=g["common_request"]
    bounds={key(r["category"]):(r["lower"],r["upper"]) for r in c["source_bounds"]};require(1<=len(bounds)<=6 and len(bounds)==len(c["source_bounds"]))
    maps={s:{key(e["source"]):key(e["target"]) for e in c[s]["mapping"]["edges"]} for s in SIDES}
    targets={s:{key(k) for k in c[s]["mapping"]["target_vocab"]} for s in SIDES}
    require(all(set(maps[s])==set(bounds) and set(maps[s].values())<=targets[s] for s in SIDES))
    orig={s:{key(r["category"]):r["count"] for r in c[s]["target_totals"]} for s in SIDES}
    intervals={s:{key(r["category"]):(r["lower"],r["upper"]) for r in g["target_intervals"][s]} for s in SIDES}
    require(all(set(orig[s])==set(intervals[s])==targets[s] for s in SIDES))
    groups=[(r["side"],{key(k) for k in r["categories"]},r["lower"],r["upper"]) for r in q["constraints"]]
    total=g["total_mass_interval"]
    return bounds,maps,targets,orig,intervals,groups,total
def evaluate(proposal,data,receipt):
    bounds,maps,targets,orig,intervals,groups,total=data
    require(type(proposal) is list and len(proposal)==len(bounds));v={}
    for r in proposal:
        exact(r,("category","count"));k=key(r["category"]);n=r["count"]
        require(k in bounds and k not in v and type(n) is int and 0<=n<=MAX);v[k]=n
    require(set(v)==set(bounds));mass=sum(v.values())
    # Direct preimage sums separately from B forward accumulation.
    p={s:{t:sum(v[k] for k in bounds if maps[s][k]==t) for t in targets[s]} for s in SIDES}
    require(all(sum(p[s].values())==mass for s in SIDES))
    bv=sum(not lo<=v[k]<=hi for k,(lo,hi) in bounds.items())
    e={s:sum(p[s][t]!=orig[s][t] for t in targets[s]) for s in SIDES}
    i={s:sum(not intervals[s][t][0]<=p[s][t]<=intervals[s][t][1] for t in targets[s]) for s in SIDES}
    tb=not total["lower"]<=mass<=total["upper"]
    gs=[sum(p[s][t] for t in ts) for s,ts,_,_ in groups]
    gv=sum(not lo<=n<=hi for n,(_,_,lo,hi) in zip(gs,groups))
    exact_member=not bv and not any(e.values())
    interval_member=not bv and not tb and not any(i.values())
    grouped=interval_member and not gv
    checks=dict(source_bound_violation_count=bv,shared_total_interval_violated=tb,original_target_mismatch_counts=e,target_interval_violation_counts=i,group_constraint_violation_count=gv,
        joint_exact_member=bool(exact_member),joint_interval_member=bool(interval_member),grouped_member=bool(grouped))
    require(all(receipt[k]==x for k,x in checks.items()))
    return v,p,gs,mass,checks
def movement(data,left,right):
    bounds,maps,targets,_,_,groups,_=data
    lv,lp,lg,lmass,_=left;rv,rp,rg,rmass,_=right
    require(lmass==rmass)
    ds={k:rv[k]-lv[k] for k in bounds}
    pos=sum(max(x,0) for x in ds.values());neg=sum(max(-x,0) for x in ds.values())
    require(pos==neg and sum(abs(x) for x in ds.values())==2*pos and sum(ds.values())==0)
    sides={}
    for s in SIDES:
        d={t:rp[s][t]-lp[s][t] for t in targets[s]}
        independent={t:sum(ds[k] for k in bounds if maps[s][k]==t) for t in targets[s]}
        require(d==independent)
        plus=sum(max(x,0) for x in d.values());minus=sum(max(-x,0) for x in d.values())
        require(plus==minus and plus<=pos and sum(abs(x) for x in d.values())==2*plus and sum(d.values())==0)
        cancelled=sum(min(sum(max(ds[k],0) for k in bounds if maps[s][k]==t),sum(max(-ds[k],0) for k in bounds if maps[s][k]==t)) for t in targets[s])
        require(cancelled+plus==pos)
        sides[s]=dict(target_count=len(d),changed_target_count=sum(x!=0 for x in d.values()),unchanged_target_count=sum(x==0 for x in d.values()),projected_increase_mass=plus,projected_decrease_mass=minus,projected_moved_mass=plus,absolute_projected_delta=2*plus,within_target_cancellation_mass=cancelled,projected_totals_unchanged=not bool(plus))
    gc=sum(a!=b for a,b in zip(lg,rg));require(len(lg)==len(rg)==len(groups))
    return dict(source_count=len(ds),changed_source_count=sum(x!=0 for x in ds.values()),unchanged_source_count=sum(x==0 for x in ds.values()),source_increase_mass=pos,source_decrease_mass=neg,source_moved_mass=pos,absolute_source_delta=2*pos,versions=sides,
        group_changed_count=gc,group_unchanged_count=len(groups)-gc,group_overlap_conservation_claimed=False)
def _audit(req,B):
    pins();exact(req,("grouped_request","grouped_receipt_sha256","left","right"));require(len(canon(req))<=MAX_INPUT)
    q=req["grouped_request"];h=req["grouped_receipt_sha256"];require(type(q) is dict and pin(h))
    records=[];reports=[]
    for name in ("left","right"):
        x=req[name];exact(x,("proposal","membership_receipt_sha256"));p=x["membership_receipt_sha256"];require(pin(p))
        inp=dict(grouped_request=q,grouped_receipt_sha256=h,proposal=x["proposal"])
        report=B.audit(inp)
        require(digest(report)==p and report["schema"]=="pocket.lattice.l08.explicit_mass_membership.v1" and report["input_sha256"]==digest(inp) and report["grouped_receipt_sha256"]==h)
        require(all(report[k] is False for k in ("actual_source_mass_inferred","assignment_selected","mapping_inferred","automatic_relaxation_performed","raw_proposal_disclosed")))
        reports.append(report)
    common_fields=("candidate_vector_count","base_joint_vector_count","joint_accepted_vector_count","domain_classification")
    require(all(reports[0][k]==reports[1][k] for k in common_fields))
    data=model(q)
    for side,b in zip(("left","right"),reports):records.append(evaluate(req[side]["proposal"],data,b))
    left,right=records
    equal=left[3]==right[3]
    status="withheld_nonmember" if not all(r["grouped_member"] for r in reports) else "withheld_unequal_total" if not equal else "compared"
    result=dict(schema="pocket.lattice.l08.paired_mass_cancellation.v1",scope="Two explicit hypothetical grouped-domain typed proposals, equal-total signed projection cancellation only; no inferred assignment or mapping.",
        request_sha256=digest(req),grouped_receipt_sha256=h,left_membership_receipt_sha256=req["left"]["membership_receipt_sha256"],right_membership_receipt_sha256=req["right"]["membership_receipt_sha256"],
        **{k:reports[0][k] for k in common_fields},left_grouped_member=reports[0]["grouped_member"],right_grouped_member=reports[1]["grouped_member"],equal_total_mass=equal,
        comparison=status,movement=movement(data,left,right) if status=="compared" else None,
        actual_source_mass_inferred=False,assignment_selected=False,mapping_inferred=False,automatic_relaxation_performed=False,raw_proposals_disclosed=False)
    require(len(canon(result))+1<=MAX_OUTPUT);return result
def audit(req):return _audit(req,load_b())
def main():
    try:
        require(not sys.argv[1:]);B=load_b();raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=B.A.unique,parse_int=B.A.integer,parse_float=B.A.real,parse_constant=B.A.no)
        sys.stdout.buffer.write(canon(_audit(q,B))+b"\n");return 0
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_PAIRED_MASS_CANCELLATION"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
