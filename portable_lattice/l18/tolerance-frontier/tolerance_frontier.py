"""Exact counterfactual uniform symmetric interval-expansion support frontier."""
import builtins
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys
import types

PINS=(
    ("reconcile.py",5846,"d8cf3106af25f4ac0679811b8f1dc6e27e1823c78f5030e81cb1f6d5439886c8"),
    ("intervals/bounds_audit.py",6536,"2d2b5c13d83fc82d2ff1873639a2c9ed9ee9f6c1decb132b9fb154911e3e1cf8"),
    ("frontier/frontier.py",5828,"12459756e223d8971ee047c888820ee762b8168b49bf43a1d6e213b51668d6c0"),
)
def _reviewed():
    root=Path(__file__).resolve().parent.parent;sources=[]
    for relative,size,digest in PINS:
        path=root/relative
        try:
            with path.open("rb") as stream:source=stream.read(size+1)
        except OSError:raise ValueError("reviewed_dependency_mismatch") from None
        if len(source)!=size or hashlib.sha256(source).hexdigest()!=digest:
            raise ValueError("reviewed_dependency_mismatch")
        sources.append((path,source))
    reconcile=types.ModuleType("_l18_reviewed_reconcile")
    bounds=types.ModuleType("_l18_reviewed_bounds")
    frontier=types.ModuleType("_l18_reviewed_frontier")
    local={"portable_lattice.l18":types.SimpleNamespace(reconcile=reconcile),
           "portable_lattice.l18.intervals":types.SimpleNamespace(bounds_audit=bounds)}
    sys_view=types.SimpleNamespace(path=list(sys.path),stdin=sys.stdin,stdout=sys.stdout,stderr=sys.stderr)
    # CPython datetime.strptime lazily imports its fixed stdlib _strptime helper.
    allowed_stdlib={"collections","datetime","_strptime","decimal","json","re","hashlib","itertools","pathlib"}
    def fixed_import(name,globals=None,locals=None,fromlist=(),level=0):
        if level!=0:raise ImportError("unreviewed relative dependency")
        if name=="sys":return sys_view
        if name in local:return local[name]
        if name in allowed_stdlib:return builtins.__import__(name,globals,locals,fromlist,level)
        raise ImportError("unreviewed dependency")
    fixed_builtins=dict(vars(builtins),__import__=fixed_import)
    for module,(path,source) in zip((reconcile,bounds,frontier),sources):
        module.__file__=str(path);module.__dict__["__builtins__"]=fixed_builtins
        exec(compile(source,str(path),"exec",dont_inherit=True),module.__dict__)
    return reconcile,bounds,frontier
try:reconcile,bounds_audit,frontier=_reviewed()
except (ValueError,ImportError):
    if __name__=="__main__":
        print('{"error":{"code":"DEPENDENCY_MISMATCH","message":"Exact reviewed L18 dependency closure required."}}',file=sys.stderr);raise SystemExit(2)
    raise

MAX_SOURCES=32
MAX_CANDIDATES=1+MAX_SOURCES**2
MAX_POSITIONS=MAX_CANDIDATES*2*MAX_SOURCES
MAX_INPUT=2*1024*1024
MAX_OUTPUT=4*1024*1024

def _check(c):
    if not c:raise ValueError("invalid tolerance frontier request")
def _canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")

def _sweep(intervals,epsilon):
    events={}
    for s,(lo,hi) in intervals.items():
        events.setdefault(lo-epsilon,[set(),set()])[0].add(s)
        events.setdefault(hi+epsilon,[set(),set()])[1].add(s)
    active=set();points=[]
    for x,(starts,ends) in sorted(events.items()):
        active.update(starts)
        point=tuple(sorted(active))
        active.difference_update(ends)
        points.append((x,point,len(active)))
    if active:raise RuntimeError("endpoint conservation")
    return max(len(p) for _,p,_ in points),points

def _regions(points,k):
    # At an endpoint the closed active set may differ from the adjacent open
    # gap. If that gap meets support k, both endpoints also meet k by closure.
    parts=[]
    def add(lo,hi,who):
        if parts and lo<=parts[-1][1]:
            a,b,w=parts[-1];parts[-1]=(a,max(b,hi),w)
        else:parts.append((lo,hi,who))
    for i,(x,point,following_count) in enumerate(points):
        if len(point)>=k:add(x,x,point)
        if i+1<len(points) and following_count>=k:
            y=points[i+1][0]
            if len(point)<k or len(points[i+1][1])<k:raise RuntimeError("closed interval invariant")
            add(x,y,point)
    return [dict(lower=str(lo),upper=str(hi),witness_coordinate=str(lo),witness_source_ids=list(who)) for lo,hi,who in parts]

def audit(req):
    _check(type(req) is dict and req.keys()=={"group_id","claims"})
    claims=req["claims"];_check(type(claims) is list and 2<=len(claims)<=MAX_SOURCES)
    original=frontier.audit(req)  # Exact pinned A validates context, unique source and numeric domain.
    intervals={r["source_id"]:(Fraction(reconcile._decimal(r["lower"])),Fraction(reconcile._decimal(r["upper"]))) for r in claims}
    n=len(intervals)
    # A support subset S is feasible at epsilon iff
    # max(original lower) - min(original upper) <= 2*epsilon.
    # Thus any strictly positive optimum occurs among these exact pair gaps.
    candidates=sorted({Fraction(0)}|{(lo-hi)/2 for lo,_ in intervals.values() for _,hi in intervals.values() if lo>hi})
    if len(candidates)>MAX_CANDIDATES:raise RuntimeError("candidate bound")
    levels=[];positions=0;evaluated=0;last_max=0
    for epsilon in candidates:
        maximum,points=_sweep(intervals,epsilon)
        evaluated+=1;positions+=len(points)
        if maximum<last_max or positions>MAX_POSITIONS:raise RuntimeError("sweep bound/invariant")
        last_max=maximum
        for k in range(len(levels)+1,maximum+1):
            regions=_regions(points,k)
            if not regions:raise RuntimeError("missing threshold regions")
            levels.append(dict(support_k=k,minimum_symmetric_expansion=str(epsilon),maximum_support_at_threshold=maximum,regions=regions,tied_region_count=len(regions)))
        if maximum==n:break
    if len(levels)!=n:raise RuntimeError("full support threshold missing")
    k0=original["maximum_compatible_sources"]
    region0=levels[k0-1]
    expected=[(Fraction(r["lower"]),Fraction(r["upper"]),r["source_ids"]) for r in original["maximum_regions"]]
    actual=[(Fraction(r["lower"]),Fraction(r["upper"]),r["witness_source_ids"]) for r in region0["regions"]]
    if region0["minimum_symmetric_expansion"]!="0" or region0["maximum_support_at_threshold"]!=k0 or actual!=expected:
        raise RuntimeError("zero expansion pinned A mismatch")
    if sum(r["minimum_symmetric_expansion"]=="0" for r in levels)!=k0:raise RuntimeError("zero expansion support mismatch")
    return dict(schema="pocket.lattice.l18.tolerance_frontier.v1",group_id=original["group_id"],context=original["context"],
        scope="counterfactual uniform nonnegative symmetric expansion of supplied same-context closed intervals only",
        source_count=n,source_revisions=original["source_revisions"],zero_expansion_maximum_support=k0,
        zero_expansion_reviewed_a_match=True,reviewed_a_receipt_sha256=hashlib.sha256(_canon(original)).hexdigest(),
        canonical_input_sha256=original["canonical_input_sha256"],support_levels=levels,
        actual_expansion_performed=False,source_removal_performed=False,source_truth_verified=False,
        reliability_estimated=False,work=dict(candidate_threshold_count=len(candidates),thresholds_evaluated=evaluated,
            endpoint_positions_processed=positions,endpoint_position_limit=MAX_POSITIONS))

def run(raw):
    _check(type(raw) is bytes and len(raw)<=MAX_INPUT)
    return audit(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=reconcile._unique,parse_int=reconcile._number,parse_float=reconcile._number,parse_constant=reconcile._number))
def main():
    try:
        out=_canon(run(sys.stdin.buffer.read(MAX_INPUT+1)));_check(len(out)<=MAX_OUTPUT)
    except (ValueError,TypeError,RecursionError,OverflowError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected one bounded explicit synthetic closed-interval tolerance request."}}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out+b"\n");return 0
if __name__=="__main__":raise SystemExit(main())
