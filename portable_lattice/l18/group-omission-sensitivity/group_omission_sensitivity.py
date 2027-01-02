"""Fixed conditional single declared-group omission sensitivity."""
from fractions import Fraction
import hashlib,json,sys,types
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS={'portable_lattice/l18/dependence-frontier/group_frontier.py': {'bytes': 9554, 'git_blob': '1e217f21ac2158838984574a194f119887d274ba', 'sha256': '812e6965acbd8d3c5e13be35b93078dfc79f892c05a2c51983bc0bf26dab1e57'}, 'portable_lattice/l18/frontier/frontier.py': {'bytes': 5828, 'git_blob': '4c071cf54c0c90d4ff053d69a4339b881e282a0e', 'sha256': '12459756e223d8971ee047c888820ee762b8168b49bf43a1d6e213b51668d6c0'}, 'portable_lattice/l18/intervals/bounds_audit.py': {'bytes': 6536, 'git_blob': '32a1c041f3055903865a1efc725a37fcd1206519', 'sha256': '2d2b5c13d83fc82d2ff1873639a2c9ed9ee9f6c1decb132b9fb154911e3e1cf8'}, 'portable_lattice/l18/reconcile.py': {'bytes': 5846, 'git_blob': '993fb32a81eb24ce5671811774df0b292cf19227', 'sha256': 'd8cf3106af25f4ac0679811b8f1dc6e27e1823c78f5030e81cb1f6d5439886c8'}}
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def digest(v):return hashlib.sha256(canon(v).encode("ascii")).hexdigest()
class Refused(ValueError):pass
def bad(code="INVALID_INPUT"):raise Refused(code)
buffers={}
try:
    for path,pin in PINS.items():
        f=ROOT/path
        if f.is_symlink():bad("DEPENDENCY_MISMATCH")
        with f.open("rb") as source:b=source.read(pin["bytes"]+1)
        if len(b)!=pin["bytes"] or hashlib.sha256(b).hexdigest()!=pin["sha256"]:bad("DEPENDENCY_MISMATCH")
        buffers[path]=b
except (OSError,Refused):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
path="portable_lattice/l18/dependence-frontier/group_frontier.py"
up=types.ModuleType("_reviewed_l18_group_frontier");up.__file__=str(ROOT/path)
exec(compile(buffers[path],up.__file__,"exec",dont_inherit=True),up.__dict__)
del buffers
MAX_INPUT=2097152
MAX_OUTPUT=4194304
def regions(atoms,flags):
    out=[]
    for (kind,lo,hi,w),yes in zip(atoms,flags):
        if not yes:continue
        if kind=="open_span" and (not out or out[-1][1]!=lo):bad("INVARIANT_FAILURE")
        if out and out[-1][1]==lo:out[-1][1]=hi
        else:out.append([lo,hi])
    return [[str(a),str(b)] for a,b in out]
def coverage(atoms,intervals):
    return [frozenset(g for g,lo,hi in intervals if lo<=w<=hi) for _,_,_,w in atoms]
def qualifying_regions(atoms,counts,k):
    ok=[n>=k for n in counts]
    if any(yes and atoms[i][0]=="open_span" and not(ok[i-1] and ok[i+1]) for i,yes in enumerate(ok)):bad("INVARIANT_FAILURE")
    return regions(atoms,ok)
def verify(actual,request,atoms,intervals,k):
    group_sets=coverage(atoms,intervals);counts=[len(a) for a in group_sets];maximum=max(counts)
    max_regions=qualifying_regions(atoms,counts,maximum)
    # Exact C maximum connected regions and group sets; direct atom counts
    # across original common grid, including removed endpoints.
    expected=[ [r["lower"],r["upper"]] for r in actual["maximum_group_regions"]]
    groups=sorted(set(g for g,_,_ in intervals))
    if actual["source_count"]!=len(intervals) or actual["declared_group_count"]!=len(groups) or actual["maximum_compatible_declared_groups"]!=maximum or max_regions!=expected or actual["maximum_group_region_count"]!=len(max_regions):bad("INVARIANT_FAILURE")
    for reg in actual["maximum_group_regions"]:
        lo,hi=Fraction(reg["lower"]),Fraction(reg["upper"])
        for (_,a,b,w),who in zip(atoms,group_sets):
            if lo<=a<=b<=hi and sorted(who)!=reg["dependence_group_ids"]:bad("INVARIANT_FAILURE")
    if actual["source_group_crosswalk"]!=sorted(request["source_groups"],key=lambda z:z["source_id"]):bad("INVARIANT_FAILURE")
    canonical={**request,"claims":sorted(request["claims"],key=lambda z:z["source_id"]),"source_groups":sorted(request["source_groups"],key=lambda z:z["source_id"])}
    if actual["canonical_input_sha256"]!=digest(canonical):bad("INVARIANT_FAILURE")
    return counts,dict(maximum_groups=maximum,maximum_regions=max_regions,target_regions=qualifying_regions(atoms,counts,k),actual_frontier_sha256=digest(actual))
def audit(req):
    if type(req) is not dict or set(req)!={"group_frontier_request","group_frontier_receipt_sha256","nominated_groups","target_k"}:bad()
    if len(canon(req).encode("ascii"))>MAX_INPUT:bad()
    r=req["group_frontier_request"];original=up.audit(r)
    if digest(original)!=req["group_frontier_receipt_sha256"]:bad("RECEIPT_BINDING")
    noms=req["nominated_groups"];k=req["target_k"]
    groups={a["source_id"]:a["dependence_group_id"] for a in r["source_groups"]};declared=set(groups.values())
    if type(noms) is not list or len(noms)>8 or any(type(g) is not str or g not in declared for g in noms) or len(set(noms))!=len(noms):bad("NOMINATION_GATE")
    if type(k) is not str or not k.isascii() or not k.isdigit() or len(k)>2 or str(int(k))!=k or not 1<=int(k)<=len(declared):bad("TARGET_GATE")
    k=int(k)
    intervals=[(groups[a["source_id"]],Fraction(a["lower"]),Fraction(a["upper"])) for a in r["claims"]]
    endpoints=sorted({v for _,lo,hi in intervals for v in (lo,hi)})
    atoms=[]
    for i,x in enumerate(endpoints):
        atoms.append(("point",x,x,x))
        if i+1<len(endpoints):
            y=endpoints[i+1];atoms.append(("open_span",x,y,(x+y)/2))
    if len(atoms)>255:bad("INVARIANT_FAILURE")
    base_counts,base=verify(original,r,atoms,intervals,k)
    baseline=dict(source_count=len(intervals),**base)
    scenarios=[]
    for g in sorted(noms):
        keep=[a for a in r["claims"] if groups[a["source_id"]]!=g]
        rem=[t for t in intervals if t[0]!=g]
        n=len(keep)
        common=dict(omitted_group=g,remaining_source_count=n,remaining_declared_group_count=len({t[0] for t in rem}))
        if n<2:
            scenarios.append(dict(**common,status="unsupported_fewer_than_two_sources",maximum_groups=None,maximum_regions=None,target_regions=None,original_maximum_regions=None,actual_frontier_sha256=None))
            continue
        scenario_request=dict(group_id=r["group_id"],claims=keep,source_groups=[a for a in r["source_groups"] if a["dependence_group_id"]!=g])
        act=up.audit(scenario_request)
        if act["context"]!=original["context"] or act["group_id"]!=original["group_id"]:bad("INVARIANT_FAILURE")
        counts,summary=verify(act,scenario_request,atoms,rem,k)
        if any(b>a or a-b>1 for a,b in zip(base_counts,counts)):bad("INVARIANT_FAILURE")
        blocks=[]
        for lo,hi in baseline["maximum_regions"]:
            out=[]
            for (kind,a,b,w),count in zip(atoms,counts):
                if Fraction(lo)<=a<=b<=Fraction(hi):
                    out.append(dict(kind=kind,lower=str(a),upper=str(b),witness_coordinate=str(w),retained_at_target=count>=k,remaining_group_support=count))
            if not out:bad("INVARIANT_FAILURE")
            status="retained" if all(x["retained_at_target"] for x in out) else "lost" if not any(x["retained_at_target"] for x in out) else "partial"
            blocks.append(dict(lower=lo,upper=hi,status=status,atoms=out))
        scenarios.append(dict(**common,status="evaluated",**summary,original_maximum_regions=blocks))
    if digest(original)!=req["group_frontier_receipt_sha256"]:bad("INVARIANT_FAILURE")
    out=dict(schema="pocket.lattice.l18.group_omission_sensitivity.v1",scope="Independent explicit hypothetical single-group omissions in supplied exact closed intervals; no source exclusion, reliability, truth, independence or recommendation.",target_k=str(k),original_request_sha256=digest(r),original_receipt_sha256=digest(original),nominated_groups=sorted(noms),original_atom_count=len(atoms),baseline=baseline,scenarios=scenarios,dependency_pins=PINS)
    if len(canon(out).encode("ascii"))>MAX_OUTPUT:bad("OUTPUT_CAP")
    return out
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        if len(raw)>MAX_INPUT:bad()
        m=up._RECONCILE
        r=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=m._unique,parse_int=m._number,parse_float=m._number,parse_constant=m._number)
        out=audit(r)
    except Refused as e:
        print(canon({"error":str(e)}),file=sys.stderr);return 2
    except (ValueError,TypeError,RuntimeError,UnicodeError,KeyError,RecursionError,OverflowError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    print(canon(out));return 0
if __name__=="__main__":raise SystemExit(main())
