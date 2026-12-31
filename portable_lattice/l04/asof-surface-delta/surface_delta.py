"""Fixed exact bitemporal identity surface delta over supplied revision sets."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType

SOURCE_PINS=(
    ("portable_lattice/l04/asof-surface/surface.py",9269,"1efcbdeea5b019387ef8bcda032c694b2d68bdde6e3109267483e61994864315"),
    ("portable_lattice/l04/bitemporal.py",5147,"aee211baa6714029fd29f1aa7c62335d99ccf89831cbafb8b08fec8e9095a3f0"))
ROOT=Path(__file__).resolve().parents[3]

def _hash(b):return hashlib.sha256(b).hexdigest()

def _load_surface():
    checked=[]
    try:
        for relative,size,pin in SOURCE_PINS:
            p=ROOT/relative
            if p.is_symlink():raise ImportError("pinned_dependency_mismatch")
            with p.open("rb") as f:raw=f.read(size+1)
            if len(raw)!=size or _hash(raw)!=pin:raise ImportError("pinned_dependency_mismatch")
            checked.append((p,raw))
    except OSError:
        raise ImportError("pinned_dependency_mismatch") from None
    # Verify the whole exact literal closure before activating A. Its existing
    # own root gate rechecks and compiles the same reviewed root bytes.
    p,raw=checked[0]
    mod=ModuleType("_lattice_l04_surface_delta_pinned_surface")
    mod.__file__=str(p)
    exec(compile(raw,str(p),"exec",dont_inherit=True),mod.__dict__)
    return mod

try:
    _SURFACE=_load_surface()
except (ImportError,OSError,SyntaxError):
    if __name__=="__main__":
        print('{"error":"pinned_dependency_mismatch"}',file=sys.stderr)
        raise SystemExit(2)
    raise

MAX_INPUT_BYTES=3*1024*1024
MAX_OUTPUT_BYTES=8*1024*1024
MAX_AXIS_BOUNDARIES=96
MAX_REFINED_CELLS=2048
MAX_LOOKUP_WORK=2_000_000
MAX_TRANSITION_ENTRIES=16_384
CATEGORIES=("gained","lost","changed","unchanged_selected","unchanged_absent")
WINDOW_KEYS=("effective_start","effective_end","known_start","known_end")

class Refused(ValueError):pass

def require(ok):
    if not ok:raise Refused("invalid_surface_delta")

def _hex(v):return type(v) is str and len(v)==64 and all(c in "0123456789abcdef" for c in v)
def _keys(v,keys):require(type(v) is dict and set(v)==set(keys))
def _canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
def _sha(v):return _hash(_canon(v))

def _map(selected):
    out={}
    for x in selected:
        _keys(x,{"entity_id","revision_id"})
        require(x["entity_id"] not in out)
        out[x["entity_id"]]=x["revision_id"]
    return out

def _category(b,a):
    if b is None:return "unchanged_absent" if a is None else "gained"
    if a is None:return "lost"
    return "unchanged_selected" if b==a else "changed"

def _areas_from_surface(report):
    totals={}
    for c in report["cells"]:
        for x in _map(c["selected"]):
            totals[x]=totals.get(x,0)+c["area_seconds_squared"]
    return totals

def audit(request):
    _keys(request,{"before","after","before_surface_sha256","after_surface_sha256"})
    require(len(_canon(request))<=MAX_INPUT_BYTES)
    for side in ("before","after"):
        _keys(request[side],{"revisions",*WINDOW_KEYS})
    require(all(request["before"][k]==request["after"][k] for k in WINDOW_KEYS))
    require(_hex(request["before_surface_sha256"]) and _hex(request["after_surface_sha256"]))
    # Both actual pinned A surfaces recomputed, including validation of every
    # supplied revision outside the positive domain. Never trust external cells.
    try:
        b=_SURFACE.surface(request["before"]);a=_SURFACE.surface(request["after"])
    except (ValueError,TypeError,OverflowError,RecursionError):
        raise Refused("invalid_surface_delta") from None
    require(_sha(b)==request["before_surface_sha256"] and _sha(a)==request["after_surface_sha256"])
    require(all(b[k]==a[k]==request["before"][k] for k in WINDOW_KEYS))
    es,ee,ks,ke=(_SURFACE._sec(b[k]) for k in WINDOW_KEYS)
    area=(ee-es)*(ke-ks)
    require(b["area_seconds_squared"]==a["area_seconds_squared"]==area)
    before_area,after_area=_areas_from_surface(b),_areas_from_surface(a)
    entities=sorted(set(before_area)|set(after_area))
    totals={entity:{k:0 for k in CATEGORIES} for entity in entities}
    # Refine union of exact compressed A cell boundaries, not raw revision
    # points; both A covers have already proven constant identity per cell.
    ecut={es,ee};kcut={ks,ke}
    for r in (b,a):
        for c in r["cells"]:
            ecut.update(_SURFACE._sec(c[k]) for k in ("effective_start","effective_end"))
            kcut.update(_SURFACE._sec(c[k]) for k in ("known_start","known_end"))
    ecut=sorted(ecut);kcut=sorted(kcut)
    require(max(len(ecut),len(kcut))<=MAX_AXIS_BOUNDARIES)
    n=(len(ecut)-1)*(len(kcut)-1)
    require(n<=MAX_REFINED_CELLS)
    require(n*4*max(1,len(b["cells"])+len(a["cells"]))<=MAX_LOOKUP_WORK)
    cells=[];probe_pairs=0;transition_count=0
    for kl,kh in zip(kcut,kcut[1:]):
        for el,eh in zip(ecut,ecut[1:]):
            corners=sorted({(el,kl),(eh-1,kl),(el,kh-1),(eh-1,kh-1)})
            before=after=None
            for e,k in corners:
                e_at,k_at=_SURFACE._stamp(e),_SURFACE._stamp(k)
                # Actual A lookup on both recomputed reports at all distinct
                # integer corners. No interpolation/extrapolation beyond cells.
                left=_map(_SURFACE.lookup(b,e_at,k_at))
                right=_map(_SURFACE.lookup(a,e_at,k_at))
                if before is None:before,after=left,right
                else:require(left==before and right==after)
                probe_pairs+=1
            da=(eh-el)*(kh-kl)
            transitions=[]
            for entity in sorted(before.keys()|after.keys()):
                p,q=before.get(entity),after.get(entity)
                category=_category(p,q)
                require(category!="unchanged_absent" and entity in totals)
                totals[entity][category]+=da
                transitions.append({"entity_id":entity,"before_revision_id":p,"after_revision_id":q,"category":category})
                transition_count+=1;require(transition_count<=MAX_TRANSITION_ENTRIES)
            cells.append({"effective_start":_SURFACE._stamp(el),"effective_end":_SURFACE._stamp(eh),
                          "known_start":_SURFACE._stamp(kl),"known_end":_SURFACE._stamp(kh),
                          "area_seconds_squared":da,"transitions":transitions})
    aggregate={k:0 for k in CATEGORIES}
    rows=[]
    for entity,t in totals.items():
        t["unchanged_absent"]=area-sum(t.values())
        require(t["unchanged_absent"]>=0)
        require(t["lost"]+t["changed"]+t["unchanged_selected"]==before_area.get(entity,0))
        require(t["gained"]+t["changed"]+t["unchanged_selected"]==after_area.get(entity,0))
        for k,v in t.items():aggregate[k]+=v
        rows.append({"entity_id":entity,"areas":t})
    checks={"refined_partition":len(cells)==n and sum(c["area_seconds_squared"] for c in cells)==area,
            "before_after_area":b["area_seconds_squared"]==a["area_seconds_squared"]==area,
            "per_entity_partition":all(sum(x["areas"].values())==area for x in rows),
            "entity_aggregate_partition":sum(aggregate.values())==area*len(entities),
            "before_selected_identity_area":aggregate["lost"]+aggregate["changed"]+aggregate["unchanged_selected"]==sum(before_area.values()),
            "after_selected_identity_area":aggregate["gained"]+aggregate["changed"]+aggregate["unchanged_selected"]==sum(after_area.values())}
    if not all(checks.values()):raise RuntimeError("surface delta conservation")
    result={k:request["before"][k] for k in WINDOW_KEYS}
    result.update(schema="pocket.lattice.l04.surface_delta.v1",
        scope="supplied selected revision identity comparison over identical explicit half-open windows only",
        before_surface_sha256=request["before_surface_sha256"],after_surface_sha256=request["after_surface_sha256"],
        canonical_request_sha256=_sha(request),
        before_surface_cell_count=b["cell_count"],after_surface_cell_count=a["cell_count"],
        area_seconds_squared=area,refined_cell_count=n,lookup_corner_pairs=probe_pairs,lookup_calls=probe_pairs*2,
        transition_entries=transition_count,selected_entity_count=len(entities),entities=rows,
        aggregate_entity_area_seconds_squared=area*len(entities),aggregate_entity_areas=aggregate,cells=cells,
        conservation=checks,source_truth_verified=False,source_completeness_verified=False,
        payload_equality_verified=False,extrapolation_performed=False)
    require(len(_canon(result))+1<=MAX_OUTPUT_BYTES)
    return result

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1);require(len(raw)<=MAX_INPUT_BYTES)
        pinned=_SURFACE._pinned_dependency(check_disk=True)
        request=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=pinned._strict_object,
                           parse_int=pinned._integer,parse_float=pinned._float,parse_constant=pinned._constant)
        output=_canon(audit(request))+b"\n"
        require(len(output)<=MAX_OUTPUT_BYTES)
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError):
        print('{"error":"invalid_surface_delta"}',file=sys.stderr)
        return 2
    sys.stdout.buffer.write(output);return 0

if __name__=="__main__":raise SystemExit(main())
