"""Exact maximum support of caller-declared groups over supplied closed bounds."""
from __future__ import annotations
import builtins
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys
import types

SOURCE_PINS=(
    ("reconcile.py",5846,"d8cf3106af25f4ac0679811b8f1dc6e27e1823c78f5030e81cb1f6d5439886c8"),
    ("intervals/bounds_audit.py",6536,"2d2b5c13d83fc82d2ff1873639a2c9ed9ee9f6c1decb132b9fb154911e3e1cf8"),
    ("frontier/frontier.py",5828,"12459756e223d8971ee047c888820ee762b8168b49bf43a1d6e213b51668d6c0"))

def _activate():
    base=Path(__file__).resolve().parent.parent;checked=[]
    for relative,size,pin in SOURCE_PINS:
        path=base/relative
        try:
            if path.is_symlink():raise ImportError("pinned_dependency_mismatch")
            with path.open("rb") as source:data=source.read(size+1)
        except OSError:
            raise ImportError("pinned_dependency_mismatch") from None
        if len(data)!=size or hashlib.sha256(data).hexdigest()!=pin:
            raise ImportError("pinned_dependency_mismatch")
        checked.append((path,data))
    # Entire literal closure verified before activating any source. Fixed
    # in-memory import edges; no global hooks, user-selected module or pyc.
    reconcile=types.ModuleType("_lattice_l18_group_pinned_reconcile")
    bounds=types.ModuleType("_lattice_l18_group_pinned_bounds")
    frontier=types.ModuleType("_lattice_l18_group_pinned_frontier")
    local={"portable_lattice.l18":types.SimpleNamespace(reconcile=reconcile),
           "portable_lattice.l18.intervals":types.SimpleNamespace(bounds_audit=bounds)}
    sys_view=types.SimpleNamespace(path=list(sys.path),stdin=sys.stdin,stdout=sys.stdout,stderr=sys.stderr)
    allowed_stdlib={"collections","datetime","_strptime","decimal","json","re","hashlib","itertools","pathlib"}
    def fixed_import(name,globals=None,locals=None,fromlist=(),level=0):
        if level:raise ImportError("unreviewed_relative_dependency")
        if name=="sys":return sys_view
        if name in local:return local[name]
        if name in allowed_stdlib:return builtins.__import__(name,globals,locals,fromlist,level)
        raise ImportError("unreviewed_dependency")
    fixed_builtins=dict(vars(builtins),__import__=fixed_import)
    compiled=[(path,compile(data,str(path),"exec",dont_inherit=True)) for path,data in checked]
    for module,(path,code) in zip((reconcile,bounds,frontier),compiled):
        module.__file__=str(path);module.__dict__["__builtins__"]=fixed_builtins
        exec(code,module.__dict__)
    return reconcile,bounds,frontier

try:
    _RECONCILE,_BOUNDS,_FRONTIER=_activate()
except (ImportError,OSError,SyntaxError):
    if __name__=="__main__":
        print('{"error":"pinned_dependency_mismatch"}',file=sys.stderr)
        raise SystemExit(2)
    raise

MAX_SOURCES=64
MAX_ATOMS=255
MAX_WITNESS_MEMBERS=16384
MAX_INPUT_BYTES=2*1024*1024
MAX_OUTPUT_BYTES=4*1024*1024

class Refused(ValueError):pass

def require(ok):
    if not ok:raise Refused("invalid_dependence_frontier")

def _keys(v,keys):require(type(v) is dict and set(v)==set(keys))
def _canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
def _sha(v):return hashlib.sha256(_canon(v)).hexdigest()

def _region_atom(kind,lo,hi,witness,active,groups,revisions):
    by_group={}
    for s in active:
        by_group.setdefault(groups[s],[]).append(s)
    return {"kind":kind,"lower":str(lo),"upper":str(hi),
            "witness_coordinate":str(witness),"active_source_count":len(active),
            "declared_group_support":len(by_group),
            "groups":[{"dependence_group_id":grp,"source_revisions":[{"source_id":s,"revision_id":revisions[s]} for s in sorted(by_group[grp])]}
                      for grp in sorted(by_group)]}

def audit(request):
    _keys(request,{"group_id","claims","source_groups"})
    require(len(_canon(request))<=MAX_INPUT_BYTES)
    claims=request["claims"]
    require(type(claims) is list and 2<=len(claims)<=MAX_SOURCES)
    # Exact A validates every same-context claim and literal source/revision.
    original=_FRONTIER.audit({"group_id":request["group_id"],"claims":claims})
    intervals={r["source_id"]:(Fraction(_RECONCILE._decimal(r["lower"])),Fraction(_RECONCILE._decimal(r["upper"]))) for r in claims}
    revisions={r["source_id"]:r["revision_id"] for r in claims}
    mapping=request["source_groups"]
    require(type(mapping) is list and len(mapping)==len(intervals))
    groups={}
    for x in mapping:
        _keys(x,{"source_id","dependence_group_id"})
        s=_RECONCILE._label(x["source_id"]);grp=_RECONCILE._label(x["dependence_group_id"])
        require(s in intervals and s not in groups)
        groups[s]=grp
    require(set(groups)==set(intervals))
    events={}
    for s,(lo,hi) in intervals.items():
        events.setdefault(lo,[set(),set()])[0].add(s)
        events.setdefault(hi,[set(),set()])[1].add(s)
    coords=sorted(events)
    atoms=[];active=set()
    for i,x in enumerate(coords):
        starts,ends=events[x]
        active.update(starts)
        atoms.append(("point",x,x,x,tuple(sorted(active))))
        active.difference_update(ends)
        if i+1<len(coords):
            y=coords[i+1]
            atoms.append(("open_span",x,y,(x+y)/2,tuple(sorted(active))))
    if active:raise RuntimeError("closed endpoint sweep conservation")
    require(len(atoms)<=MAX_ATOMS)
    # Independent source-set parity to pinned A, including all tied source
    # maxima. A maximum set has a nonempty closed common intersection.
    source_max=max(len(x[4]) for x in atoms)
    source_sets={x[4] for x in atoms if len(x[4])==source_max}
    source_regions=sorted((max(intervals[s][0] for s in sources),min(intervals[s][1] for s in sources),sources)
                          for sources in source_sets)
    expected=[(Fraction(x["lower"]),Fraction(x["upper"]),tuple(x["source_ids"])) for x in original["maximum_regions"]]
    require(source_max==original["maximum_compatible_sources"] and source_regions==expected)
    support=[frozenset(groups[s] for s in x[4]) for x in atoms]
    maximum=max(len(x) for x in support)
    require(maximum>=1 and maximum<=source_max)
    regions=[];witness_count=0
    for i,(kind,lo,hi,point,who) in enumerate(atoms):
        group_set=support[i]
        if len(group_set)!=maximum:continue
        # Any qualifying open interval has both endpoints qualifying by closed
        # interval semantics. At maximum support connected atoms share group
        # identities; their within-group source membership may change.
        if kind=="open_span":
            require(i>0 and i+1<len(atoms) and support[i-1]==group_set==support[i+1])
        witness=_region_atom(kind,lo,hi,point,who,groups,revisions)
        witness_count+=len(who);require(witness_count<=MAX_WITNESS_MEMBERS)
        if regions and Fraction(regions[-1]["upper"])==lo:
            require(regions[-1]["dependence_group_ids"]==sorted(group_set))
            regions[-1]["upper"]=str(hi)
            regions[-1]["atoms"].append(witness)
        else:
            regions.append({"lower":str(lo),"upper":str(hi),"dependence_group_ids":sorted(group_set),"atoms":[witness]})
    require(bool(regions))
    all_groups=sorted(set(groups.values()))
    result={"schema":"pocket.lattice.l18.dependence_frontier.v1",
            "scope":"supplied same-context closed intervals and exhaustive caller-declared dependence groups only",
            "group_id":original["group_id"],"context":original["context"],
            "source_count":len(intervals),"declared_group_count":len(all_groups),
            "source_group_crosswalk":[{"source_id":s,"dependence_group_id":groups[s]} for s in sorted(groups)],
            "source_max_compatible_sources":source_max,"source_maximum_regions":original["maximum_regions"],
            "source_frontier_sha256":_sha(original),"source_frontier_parity_verified":True,
            "maximum_compatible_declared_groups":maximum,
            "multi_group_compatibility_available":maximum>=2,
            "declared_groups_not_simultaneously_represented":len(all_groups)-maximum,
            "maximum_group_region_count":len(regions),"maximum_group_regions":regions,
            "atom_count":len(atoms),"witness_member_entries":witness_count,
            "canonical_input_sha256":_sha({"group_id":request["group_id"],
                    "claims":sorted(claims,key=lambda r:r["source_id"]),
                    "source_groups":sorted(mapping,key=lambda r:r["source_id"])}),
            "independence_inferred":False,"source_truth_verified":False,
            "reliability_estimated":False,"source_removal_performed":False,
            "actual_group_dependence_verified":False,"source_completeness_verified":False}
    require(len(_canon(result))+1<=MAX_OUTPUT_BYTES)
    return result

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1);require(len(raw)<=MAX_INPUT_BYTES)
        request=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_RECONCILE._unique,
                           parse_int=_RECONCILE._number,parse_float=_RECONCILE._number,parse_constant=_RECONCILE._number)
        out=_canon(audit(request))+b"\n";require(len(out)<=MAX_OUTPUT_BYTES)
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError):
        print('{"error":"invalid_dependence_frontier"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0

if __name__=="__main__":raise SystemExit(main())
