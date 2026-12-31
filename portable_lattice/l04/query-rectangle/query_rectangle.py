"""Fixed bounded synthetic bitemporal query acceptance and connectivity."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType

SOURCE_PINS=(
    ("portable_lattice/l04/asof-surface/surface.py",9269,"1efcbdeea5b019387ef8bcda032c694b2d68bdde6e3109267483e61994864315"),
    ("portable_lattice/l04/bitemporal.py",5147,"aee211baa6714029fd29f1aa7c62335d99ccf89831cbafb8b08fec8e9095a3f0"),
)
ROOT=Path(__file__).resolve().parents[3]
def _hash(b):return hashlib.sha256(b).hexdigest()
def _canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
def _sha(v):return _hash(_canon(v))
def _read_pins():
    checked=[]
    try:
        for relative,size,pin in SOURCE_PINS:
            p=ROOT/relative
            if p.is_symlink():raise ImportError("pinned_dependency_mismatch")
            with p.open("rb") as f:raw=f.read(size+1)
            if len(raw)!=size or _hash(raw)!=pin:raise ImportError("pinned_dependency_mismatch")
            checked.append((p,raw))
    except OSError:raise ImportError("pinned_dependency_mismatch") from None
    return checked
def _load_surface():
    # All literal closure bytes preflighted before activation. Compile exact
    # checked A bytes; its existing exact root gate checks original selector.
    p,raw=_read_pins()[0]
    mod=ModuleType("_lattice_l04_query_rectangle_exact_A")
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

MAX_INPUT_BYTES=2*1024*1024
MAX_OUTPUT_BYTES=8*1024*1024
MAX_ALLOWED=256
MAX_REFINED_CELLS=2048
MAX_LOOKUP_WORK=2_000_000
MAX_AXIS_BOUNDARIES=64
STATUSES=("allowed_selected","disallowed_selected","no_selection")
WINDOW=("effective_start","effective_end","known_start","known_end")
class Refused(ValueError):pass
def require(ok):
    if not ok:raise Refused("invalid_query_rectangle")
def _hex(v):return type(v) is str and len(v)==64 and all(c in "0123456789abcdef" for c in v)
def _revision(selection,entity):
    hits=[r["revision_id"] for r in selection if r["entity_id"]==entity]
    require(len(hits)<=1)
    return hits[0] if hits else None
def _status(rev,allowed):
    if rev is None:return "no_selection"
    return "allowed_selected" if rev in allowed else "disallowed_selected"
def _components(cells,nx,ny,identity):
    """Flood edge-neighbor grid only; diagonal contact does not connect."""
    pending=set(range(len(cells)));components=[]
    def label(i):
        c=cells[i]
        return (c["status"],c["revision_id"]) if identity else c["status"]
    while pending:
        start=min(pending);pending.remove(start);todo=[start];group=[start];target=label(start)
        while todo:
            i=todo.pop();x,y=i%nx,i//nx
            neighbors=[]
            if x>0:neighbors.append(i-1)
            if x+1<nx:neighbors.append(i+1)
            if y>0:neighbors.append(i-nx)
            if y+1<ny:neighbors.append(i+nx)
            for j in neighbors:
                if j in pending and label(j)==target:
                    pending.remove(j);todo.append(j);group.append(j)
        group.sort();c=cells[start]
        comp=dict(status=c["status"],cell_ids=group,area_seconds_squared=sum(cells[i]["area_seconds_squared"] for i in group),
                  minimum_witness=dict(effective_at=c["effective_start"],known_at=c["known_start"],cell_id=start))
        if identity:comp["revision_id"]=c["revision_id"]
        components.append(comp)
    return components

def audit(request):
    _read_pins()
    require(type(request) is dict and set(request)=={"surface","surface_sha256","entity_id","allowed_revision_ids"})
    require(len(_canon(request))<=MAX_INPUT_BYTES)
    require(_hex(request["surface_sha256"]))
    selector=_SURFACE._pinned_dependency(check_disk=True)
    entity=selector._string(request["entity_id"],selector.MAX_KEY,nonblank=True)
    raw_ids=request["allowed_revision_ids"]
    require(type(raw_ids) is list and len(raw_ids)<=MAX_ALLOWED)
    allowed={selector._string(r,selector.MAX_KEY,nonblank=True) for r in raw_ids}
    require(len(allowed)==len(raw_ids))
    # Actual A validates every supplied revision incl. excluded/future and
    # rejects invalid/inconsistent input. Never accept external cell tables.
    s=_SURFACE.surface(request["surface"])
    require(_sha(s)==request["surface_sha256"])
    es,ee,ks,ke=(_SURFACE._sec(s[k]) for k in WINDOW)
    area=(ee-es)*(ke-ks);require(area==s["area_seconds_squared"])
    ecut={es,ee};kcut={ks,ke}
    projected={k:0 for k in STATUSES};projected_identity={}
    for c in s["cells"]:
        ecut.update(_SURFACE._sec(c[k]) for k in WINDOW[:2])
        kcut.update(_SURFACE._sec(c[k]) for k in WINDOW[2:])
        rev=_revision(c["selected"],entity);a=c["area_seconds_squared"]
        projected[_status(rev,allowed)]+=a;projected_identity[rev]=projected_identity.get(rev,0)+a
    ec,kc=sorted(ecut),sorted(kcut);nx,ny=len(ec)-1,len(kc)-1;n=nx*ny
    require(max(len(ec),len(kc))<=MAX_AXIS_BOUNDARIES and n<=MAX_REFINED_CELLS)
    require(n*4*max(1,len(s["cells"]))<=MAX_LOOKUP_WORK)
    totals={k:0 for k in STATUSES};identity_totals={};cells=[];probes=0
    for kl,kh in zip(kc,kc[1:]):
        for el,eh in zip(ec,ec[1:]):
            # Actual A lookup exact at every distinct integer corner; A's
            # event boundaries already ensure constant selection in rectangle.
            revisions=set()
            for e,k in sorted({(el,kl),(eh-1,kl),(el,kh-1),(eh-1,kh-1)}):
                revisions.add(_revision(_SURFACE.lookup(s,_SURFACE._stamp(e),_SURFACE._stamp(k)),entity))
                probes+=1
            require(len(revisions)==1);rev=revisions.pop()
            status=_status(rev,allowed);a=(eh-el)*(kh-kl)
            totals[status]+=a;identity_totals[rev]=identity_totals.get(rev,0)+a
            cells.append(dict(cell_id=len(cells),effective_start=_SURFACE._stamp(el),effective_end=_SURFACE._stamp(eh),
                              known_start=_SURFACE._stamp(kl),known_end=_SURFACE._stamp(kh),area_seconds_squared=a,status=status,revision_id=rev))
    require(len(cells)==n and totals==projected and identity_totals==projected_identity and sum(totals.values())==area)
    status_components=_components(cells,nx,ny,False)
    identity_components=_components(cells,nx,ny,True)
    for groups,by_identity in ((status_components,False),(identity_components,True)):
        enumerated=[i for c in groups for i in c["cell_ids"]]
        require(sorted(enumerated)==list(range(n)))
        require(sum(c["area_seconds_squared"] for c in groups)==area)
        sums={}
        for c in groups:
            key=c["revision_id"] if by_identity else c["status"]
            sums[key]=sums.get(key,0)+c["area_seconds_squared"]
        require(sums==identity_totals if by_identity else all(sums.get(k,0)==v for k,v in totals.items()))
    acceptance=("unavailable_zero_area" if not area else "all" if totals["allowed_selected"]==area else
                "none" if not totals["allowed_selected"] else "partial")
    witnesses={}
    for c in status_components:
        witnesses.setdefault(c["status"],c["minimum_witness"])
    result={k:s[k] for k in WINDOW}
    result.update(schema="pocket-lattice-l04-v3-c/1",surface_sha256=request["surface_sha256"],
        input_sha256=_sha(request),allowed_set_sha256=_sha(sorted(allowed)),allowed_count=len(allowed),
        entity_id=entity,area_seconds_squared=area,areas=totals,acceptance=acceptance,
        refined_cells=n,actual_A_lookup_probes=probes,cells=cells,status_components=status_components,
        identity_components=identity_components,minimum_class_witnesses=witnesses,
        protected_scope="supplied_declared_window_and_selected_identity_only")
    require(len(_canon(result))<=MAX_OUTPUT_BYTES)
    return result

def main():
    try:
        require(not sys.argv[1:])
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1);require(len(raw)<=MAX_INPUT_BYTES)
        selector=_SURFACE._pinned_dependency(check_disk=True)
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=selector._strict_object,
                       parse_constant=selector._constant,parse_float=selector._float,parse_int=selector._integer)
        sys.stdout.buffer.write(_canon(audit(req))+b"\n");return 0
    except (ImportError,OSError,ValueError,TypeError,OverflowError,RecursionError):
        print('{"error":"invalid_query_rectangle"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
