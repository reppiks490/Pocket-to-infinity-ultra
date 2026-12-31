"""Exact two-scenario declared group target frontier set comparison."""
from __future__ import annotations
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType

ROOT=Path(__file__).resolve().parents[3]
PINS=(
    ("portable_lattice/l18/dependence-frontier/group_frontier.py",9554,"812e6965acbd8d3c5e13be35b93078dfc79f892c05a2c51983bc0bf26dab1e57"),
    ("portable_lattice/l18/frontier/frontier.py",5828,"12459756e223d8971ee047c888820ee762b8168b49bf43a1d6e213b51668d6c0"),
    ("portable_lattice/l18/intervals/bounds_audit.py",6536,"2d2b5c13d83fc82d2ff1873639a2c9ed9ee9f6c1decb132b9fb154911e3e1cf8"),
    ("portable_lattice/l18/reconcile.py",5846,"d8cf3106af25f4ac0679811b8f1dc6e27e1823c78f5030e81cb1f6d5439886c8"),
)
MAX_INPUT=4*1024*1024
MAX_OUTPUT=4*1024*1024
MAX_ATOMS=511
MAX_GROUP_MEMBERS=16384
CLASSES=("both","old_only","new_only","neither")
class PinError(ValueError):pass
def require(ok):
    if not ok:raise ValueError("INVALID_VERSION_FRONTIER_DELTA")
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(v):return hashlib.sha256(canon(v)).hexdigest()
def _digest(s):require(type(s) is str and len(s)==64 and all(c in "0123456789abcdef" for c in s));return s
def _pins():
    saved=[]
    for rel,size,pin in PINS:
        p=ROOT/rel
        try:
            if p.is_symlink():raise PinError("DEPENDENCY_MISMATCH")
            with p.open("rb") as f:b=f.read(size+1)
        except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
        if len(b)!=size or hashlib.sha256(b).hexdigest()!=pin:raise PinError("DEPENDENCY_MISMATCH")
        saved.append((p,b))
    return saved
def _load():
    # Full reviewed literal closure verified before activating exact held C.
    # Its reviewed nested private loader independently checks A/bounds/root.
    p,b=_pins()[0];m=ModuleType("_lattice_l18_version_delta_exact_C");m.__file__=str(p)
    exec(compile(b,str(p),"exec",dont_inherit=True),m.__dict__)
    return m
try:C=_load()
except (PinError,OSError,ImportError,SyntaxError):
    if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
    raise

def _at(intervals,groups,x):
    sources=sorted(s for s,(lo,hi) in intervals.items() if lo<=x<=hi)
    by={}
    for s in sources:by.setdefault(groups[s],[]).append(s)
    return sources,by
def _coords(intervals):
    return {p for pair in intervals.values() for p in pair}
def _grid(coords):
    points=sorted(coords);out=[]
    for i,x in enumerate(points):
        out.append(("point",x,x,x))
        if i+1<len(points):
            y=points[i+1];out.append(("open_span",x,y,(x+y)/2))
    require(len(out)<=MAX_ATOMS)
    return out
def _regions(atoms,accept):
    """Maximal runs of consecutive qualifying atoms, exact endpoint flags."""
    result=[];active=None
    for atom in atoms:
        kind=atom["kind"]
        if accept(atom):
            if active is None:
                active={"lower":atom["lower"],"upper":atom["upper"],"lower_closed":kind=="point","upper_closed":kind=="point"}
            else:
                active["upper"]=atom["upper"];active["upper_closed"]=kind=="point"
        elif active is not None:
            result.append(active);active=None
    if active is not None:result.append(active)
    return result

def _one(wrapper):
    exact(wrapper,("scenario_revision_id","frontier_request","receipt_sha256"))
    label=C._RECONCILE._label(wrapper["scenario_revision_id"]);expected=_digest(wrapper["receipt_sha256"])
    req=wrapper["frontier_request"]
    # Actual C validates full source-scoped claims and caller declared groups;
    # separately reconstruct every own-grid point/open span and max region.
    report=C.audit(req);require(sha(report)==expected)
    intervals={r["source_id"]:(Fraction(C._RECONCILE._decimal(r["lower"])),Fraction(C._RECONCILE._decimal(r["upper"]))) for r in req["claims"]}
    revisions={r["source_id"]:r["revision_id"] for r in req["claims"]}
    groups={r["source_id"]:r["dependence_group_id"] for r in req["source_groups"]}
    require(set(intervals)==set(revisions)==set(groups))
    require(report["source_group_crosswalk"]==[dict(source_id=s,dependence_group_id=groups[s]) for s in sorted(groups)])
    require(report["canonical_input_sha256"]==sha(dict(group_id=req["group_id"],claims=sorted(req["claims"],key=lambda r:r["source_id"]),source_groups=sorted(req["source_groups"],key=lambda r:r["source_id"]))))
    own=_grid(_coords(intervals));membership=[_at(intervals,groups,a[3]) for a in own]
    require(report["atom_count"]==len(own) and report["declared_group_count"]==len(set(groups.values())) and report["source_count"]==len(intervals))
    group_max=max(len(by) for sources,by in membership);source_max=max(len(sources) for sources,by in membership)
    require(group_max==report["maximum_compatible_declared_groups"] and source_max==report["source_max_compatible_sources"])
    # Source-set intersection parity to actual C's retained A source regions.
    max_sets={tuple(sources) for sources,by in membership if len(sources)==source_max}
    source_regions=sorted((max(intervals[s][0] for s in members),min(intervals[s][1] for s in members),members) for members in max_sets)
    require(source_regions==[(Fraction(r["lower"]),Fraction(r["upper"]),tuple(r["source_ids"])) for r in report["source_maximum_regions"]])
    # Independently build exact maximum-region memberships and atom witnesses
    # using direct point/midpoint tests, not C's endpoint event sweep.
    regions=[];active=None;witness_entries=0
    for (kind,lo,hi,x),(sources,by) in zip(own,membership):
        if len(by)!=group_max:
            if active is not None:regions.append(active);active=None
            continue
        gids=sorted(by)
        r=dict(kind=kind,lower=str(lo),upper=str(hi),witness_coordinate=str(x),active_source_count=len(sources),declared_group_support=len(by),
               groups=[dict(dependence_group_id=g,source_revisions=[dict(source_id=s,revision_id=revisions[s]) for s in sorted(by[g])]) for g in gids])
        witness_entries+=len(sources)
        if active is None:active=dict(lower=str(lo),upper=str(hi),dependence_group_ids=gids,atoms=[r])
        else:
            require(active["dependence_group_ids"]==gids and active["upper"]==str(lo))
            active["upper"]=str(hi);active["atoms"].append(r)
    if active is not None:regions.append(active)
    require(regions==report["maximum_group_regions"] and len(regions)==report["maximum_group_region_count"] and witness_entries==report["witness_member_entries"])
    # Each maximum region starts/ends at a qualifying closed endpoint.
    require(all(r["atoms"][0]["kind"]==r["atoms"][-1]["kind"]=="point" for r in regions))
    return label,report,intervals,groups,revisions,expected

def audit(req):
    _pins()
    exact(req,("old","new","target_k"));require(len(canon(req))<=MAX_INPUT)
    k_raw=req["target_k"];require(type(k_raw) is str and 1<=len(k_raw)<=2 and k_raw.isascii() and k_raw.isdecimal() and not k_raw.startswith("0"))
    k=int(k_raw);require(1<=k<=64)
    old,new=(_one(req[s]) for s in ("old","new"))
    require(old[0]!=new[0] and old[1]["context"]==new[1]["context"])
    # Distinct scenario revision labels are caller declarations; source claim
    # revisions remain source-scoped. Reusing exact same literal identity
    # with conflicting numeric bounds refuses, but declared group mappings
    # may differ and no cross-version chronology/identity inferred.
    reused=0
    for s in old[2].keys()&new[2].keys():
        if old[4][s]==new[4][s]:
            require(old[2][s]==new[2][s]);reused+=1
    grid=_grid(_coords(old[2])|_coords(new[2]));atoms=[];members=0
    for kind,lo,hi,x in grid:
        old_ids=sorted(_at(old[2],old[3],x)[1]);new_ids=sorted(_at(new[2],new[3],x)[1])
        members+=len(old_ids)+len(new_ids);require(members<=MAX_GROUP_MEMBERS)
        o=len(old_ids)>=k;n=len(new_ids)>=k
        category="both" if o and n else "old_only" if o else "new_only" if n else "neither"
        atoms.append(dict(kind=kind,lower=str(lo),upper=str(hi),witness_coordinate=str(x),old_group_ids=old_ids,new_group_ids=new_ids,
                          old_group_support=len(old_ids),new_group_support=len(new_ids),classification=category))
    require(bool(atoms))
    class_regions={c:_regions(atoms,lambda a:a["classification"]==c) for c in CLASSES}
    class_totals={}
    for c in CLASSES:
        selected=[a for a in atoms if a["classification"]==c]
        class_totals[c]=dict(point_atoms=sum(a["kind"]=="point" for a in selected),
                             open_span_atoms=sum(a["kind"]=="open_span" for a in selected),
                             coordinate_width=str(sum((Fraction(a["upper"])-Fraction(a["lower"]) for a in selected),Fraction(0))))
    require(sum(v["point_atoms"]+v["open_span_atoms"] for v in class_totals.values())==len(atoms))
    require(sum(Fraction(v["coordinate_width"]) for v in class_totals.values())==Fraction(atoms[-1]["upper"])-Fraction(atoms[0]["lower"]))
    summaries={}
    for side,data,allowed in (("old",old,{"both","old_only"}),("new",new,{"both","new_only"})):
        label,r,*_=data
        maximum=r["maximum_compatible_declared_groups"]
        require(max(a[side+"_group_support"] for a in atoms)==maximum)
        target_regions=_regions(atoms,lambda a:a["classification"] in allowed)
        require(all(r["lower_closed"] and r["upper_closed"] for r in target_regions))
        require(bool(target_regions)==(maximum>=k))
        summaries[side]=dict(scenario_revision_id=label,frontier_receipt_sha256=data[-1],canonical_input_sha256=r["canonical_input_sha256"],
            source_group_crosswalk=r["source_group_crosswalk"],declared_group_count=r["declared_group_count"],source_count=r["source_count"],
            maximum_compatible_declared_groups=maximum,maximum_compatible_sources=r["source_max_compatible_sources"],target_regions=target_regions)
    require(all(r["lower_closed"] and r["upper_closed"] for r in class_regions["both"]))
    result=dict(schema="pocket.lattice.l18.version_frontier_delta.v1",
        scope="Two separately evaluated explicit scenarios within identical literal measurement context; exact coordinate-set partition, no source pooling, actual chronology or source truth.",
        input_sha256=sha(req),context=old[1]["context"],target_k=k,old=summaries["old"],new=summaries["new"],
        reused_literal_source_revision_count=reused,common_finite_hull=dict(lower=atoms[0]["lower"],upper=atoms[-1]["upper"]),
        classification_outside_finite_hull="neither",common_atom_count=len(atoms),listed_group_memberships=members,
        atoms=atoms,class_regions=class_regions,class_totals=class_totals,
        actual_source_removal_performed=False,independence_inferred=False,source_truth_verified=False)
    require(len(canon(result))+1<=MAX_OUTPUT)
    return result

def main():
    try:
        require(not sys.argv[1:])
        raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        r=C._RECONCILE
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=r._unique,parse_int=r._number,parse_float=r._number,parse_constant=r._number)
        sys.stdout.buffer.write(canon(audit(req))+b"\n");return 0
    except (PinError,ValueError,TypeError,KeyError,RecursionError,OverflowError,OSError):
        print('{"error":"INVALID_VERSION_FRONTIER_DELTA"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
