"""Fixed exact declared paired-group support, not inferred source identity."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l18/version-frontier-delta/version_frontier_delta.py",11656,"29f65e0dd41bb24b90b3bbb640c37a6c62d90d807a901fcb1cd69a4853488df1"),
("portable_lattice/l18/dependence-frontier/group_frontier.py",9554,"812e6965acbd8d3c5e13be35b93078dfc79f892c05a2c51983bc0bf26dab1e57"),
("portable_lattice/l18/frontier/frontier.py",5828,"12459756e223d8971ee047c888820ee762b8168b49bf43a1d6e213b51668d6c0"),
("portable_lattice/l18/intervals/bounds_audit.py",6536,"2d2b5c13d83fc82d2ff1873639a2c9ed9ee9f6c1decb132b9fb154911e3e1cf8"),
("portable_lattice/l18/reconcile.py",5846,"d8cf3106af25f4ac0679811b8f1dc6e27e1823c78f5030e81cb1f6d5439886c8"))
MAX_BYTES=4*1024*1024
CATEGORIES=("both_paired_target","both_without_paired_target","old_only","new_only","neither")
STATUS=("both","old_only","new_only","neither")
def require(ok):
    if not ok:raise ValueError("INVALID_PAIRED_GROUP_SURVIVAL")
def exact(x,keys):require(type(x) is dict and set(x)==set(keys))
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def pins():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        require(not p.is_symlink())
        with p.open("rb") as f:b=f.read(n+1)
        require(len(b)==n and hashlib.sha256(b).hexdigest()==h)
        out.append((p,b))
    return out
try:
    p,b=pins()[0]
    E=ModuleType("_lattice_l18_exact_E");E.__file__=str(p)
    exec(compile(b,str(p),"exec",dont_inherit=True),E.__dict__)
except (ValueError,OSError,ImportError,SyntaxError):
    if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
    raise
def status(o,n):return "both" if o and n else "old_only" if o else "new_only" if n else "neither"
def regions(atoms,accept):
    out=[];cur=None
    for a in atoms:
        if accept(a):
            closed=a["kind"]=="point"
            if cur is None:cur=dict(lower=a["lower"],upper=a["upper"],lower_closed=closed,upper_closed=closed)
            else:cur["upper"]=a["upper"];cur["upper_closed"]=closed
        elif cur is not None:out.append(cur);cur=None
    if cur is not None:out.append(cur)
    return out
def totals(atoms):
    return dict(point_atoms=sum(a["kind"]=="point" for a in atoms),open_span_atoms=sum(a["kind"]=="open_span" for a in atoms),
                coordinate_width=str(sum((Fraction(a["upper"])-Fraction(a["lower"]) for a in atoms),Fraction(0))))
def rows(wrapper):
    q=wrapper["frontier_request"]
    g={x["source_id"]:x["dependence_group_id"] for x in q["source_groups"]}
    return [(g[r["source_id"]],Fraction(r["lower"]),Fraction(r["upper"])) for r in q["claims"]]
def audit(req):
    pins()
    exact(req,("version_request","version_receipt_sha256","group_pairs"))
    require(len(canon(req))<=MAX_BYTES)
    digest=req["version_receipt_sha256"]
    require(type(digest) is str and len(digest)==64 and all(c in "0123456789abcdef" for c in digest))
    e=E.audit(req["version_request"]);require(sha(e)==digest)
    old,new=[rows(req["version_request"][s]) for s in ("old","new")]
    og={g for g,_,_ in old};ng={g for g,_,_ in new}
    pp=req["group_pairs"];require(type(pp) is list and 1<=len(pp)<=64)
    pairs=[]
    for p in pp:
        exact(p,("old_group_id","new_group_id"));a,b=p["old_group_id"],p["new_group_id"]
        require(type(a) is str and type(b) is str and a in og and b in ng)
        pairs.append((a,b))
    pairs.sort();mo={a for a,b in pairs};mn={b for a,b in pairs}
    require(len(mo)==len(mn)==len(pairs))
    xs=sorted({x for g,a,b in old+new for x in (a,b)})
    grid=[]
    for i,x in enumerate(xs):
        grid.append(("point",x,x,x))
        if i+1<len(xs):y=xs[i+1];grid.append(("open_span",x,y,(x+y)/2))
    require(len(grid)==e["common_atom_count"]==len(e["atoms"])<=511 and len(grid)*len(pairs)<=32704)
    k=e["target_k"];atoms=[];members=0
    for (kind,lo,hi,x),origin in zip(grid,e["atoms"]):
        o={g for g,a,b in old if a<=x<=b};n={g for g,a,b in new if a<=x<=b}
        cls=status(len(o)>=k,len(n)>=k)
        geometry=dict(kind=kind,lower=str(lo),upper=str(hi),witness_coordinate=str(x))
        members+=len(o)+len(n)
        require(origin==dict(**geometry,old_group_ids=sorted(o),new_group_ids=sorted(n),old_group_support=len(o),new_group_support=len(n),classification=cls))
        ps=[status(a in o,b in n) for a,b in pairs]
        counts={c:ps.count(c) for c in STATUS}
        uo=len(o-mo);un=len(n-mn)
        require(counts["both"]+counts["old_only"]+uo==len(o) and counts["both"]+counts["new_only"]+un==len(n) and sum(counts.values())==len(pairs))
        category=("both_paired_target" if counts["both"]>=k else "both_without_paired_target") if cls=="both" else cls
        atoms.append(dict(**geometry,original_classification=cls,classification=category,old_group_support=len(o),new_group_support=len(n),
                          pair_states=ps,pair_counts=counts,unmatched_old_active=uo,unmatched_new_active=un))
    require(members==e["listed_group_memberships"]<=16384)
    for c in STATUS:
        require(regions(atoms,lambda a:a["original_classification"]==c)==e["class_regions"][c])
        require(totals([a for a in atoms if a["original_classification"]==c])==e["class_totals"][c])
    class_regions={c:regions(atoms,lambda a:a["classification"]==c) for c in CATEGORIES}
    class_totals={c:totals([a for a in atoms if a["classification"]==c]) for c in CATEGORIES}
    pair_summaries=[dict(old_group_id=a,new_group_id=b,states={c:totals([x for x in atoms if x["pair_states"][i]==c]) for c in STATUS}) for i,(a,b) in enumerate(pairs)]
    result=dict(schema="pocket.lattice.l18.paired_group_survival.v1",scope="Explicit caller-declared group correspondence across independently evaluated same-context scenarios; finite-hull geometry, no inferred true identity or source truth.",
                input_sha256=sha(req),version_receipt_sha256=digest,target_k=k,common_finite_hull=e["common_finite_hull"],
                outside_finite_hull="neither",original_both_regions=e["class_regions"]["both"],group_pairs=[dict(old_group_id=a,new_group_id=b) for a,b in pairs],
                unmatched_old_declared_count=len(og-mo),unmatched_new_declared_count=len(ng-mn),common_atom_count=len(atoms),
                atoms=atoms,class_regions=class_regions,class_totals=class_totals,pair_summaries=pair_summaries,
                source_truth_verified=False,source_ranking_performed=False,group_equivalence_inferred=False)
    require(len(canon(result))+1<=MAX_BYTES)
    return result
def main():
    try:
        require(not sys.argv[1:])
        raw=sys.stdin.buffer.read(MAX_BYTES+1);require(len(raw)<=MAX_BYTES)
        r=E.C._RECONCILE
        q=json.loads(raw.decode("utf8","strict"),object_pairs_hook=r._unique,parse_int=r._number,parse_float=r._number,parse_constant=r._number)
        sys.stdout.buffer.write(canon(audit(q))+b"\n");return 0
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError,OSError):
        print('{"error":"INVALID_PAIRED_GROUP_SURVIVAL"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
