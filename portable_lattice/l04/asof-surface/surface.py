"""Bounded synthetic offline effective x known revision-identity surface."""
from __future__ import annotations
import datetime as dt
import hashlib
import json
import pathlib
import sys
import types

PINNED_SHA = "aee211baa6714029fd29f1aa7c62335d99ccf89831cbafb8b08fec8e9095a3f0"
PINNED_BYTES = 5147
_PINNED = None

def _pinned_dependency(*, check_disk=False):
    """Load only exact reviewed bytes from the literal sibling dependency.
    
    Hash before compilation. No sys.path module resolution, pyc, or input
    controlled path. Compile the same bytes that were verified, not a second
    read. Cached module remains the known in-memory source; API entry points
    additionally recheck disk bytes so subsequent tampering is refused.
    """
    global _PINNED
    if _PINNED is not None and not check_disk:
        return _PINNED
    path=pathlib.Path(__file__).resolve().parent.parent/"bitemporal.py"
    try:
        if path.is_symlink():
            raise ValueError("Pinned dependency must be a literal file.")
        with path.open("rb") as f:
            raw=f.read(PINNED_BYTES+1)
    except OSError:
        raise ValueError("Pinned dependency unavailable.") from None
    if len(raw)!=PINNED_BYTES or hashlib.sha256(raw).hexdigest()!=PINNED_SHA:
        raise ValueError("Pinned dependency mismatch.")
    if _PINNED is None:
        module=types.ModuleType("_pocket_l04_exact_pinned")
        module.__file__=str(path)
        # Only the previously reviewed, exact SHA-pinned bytes get compiled.
        exec(compile(raw,str(path),"exec"),module.__dict__)
        _PINNED=module
    return _PINNED

MAX_INPUT_BYTES = 1024 * 1024
MAX_ROWS = 256
MAX_AXIS_BOUNDARIES = 64
MAX_ATOMIC_RECTANGLES = 3969
MAX_WORK = 250_000
MAX_STATE_ENTRIES = 16_384
MAX_OUTPUT_BYTES = 8 * 1024 * 1024
FIELDS = {"revisions", "effective_start", "effective_end", "known_start", "known_end"}
EPOCH = dt.datetime(1, 1, 1, tzinfo=dt.timezone.utc)

def _sec(s):
    _pinned_dependency()._timestamp(s)
    t=dt.datetime.fromisoformat(s[:-1]+"+00:00")-EPOCH
    return t.days*86400+t.seconds

def _stamp(s):
    return (EPOCH+dt.timedelta(seconds=s)).isoformat().replace("+00:00","Z")

def encode(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")

def _identity(state):
    return [{"entity_id":entity,"revision_id":rev} for entity,rev in state]

def _pinned_state(rows,e,k):
    result=_pinned_dependency().retrieve(rows,_stamp(e),_stamp(k))
    return tuple((r["entity_id"],r["revision_id"]) for r in result["selected"])

def _select(rows,e,k):
    best={}
    for entity,rev,eff,rec in rows:
        if eff<=e and rec<=k:
            if entity not in best or (eff,rec)>best[entity][:2]:
                best[entity]=(eff,rec,rev)
    return tuple((entity,best[entity][2]) for entity in sorted(best))

def _make_cell(rect,state):
    es,ee,ks,ke=rect
    return dict(effective_start=_stamp(es),effective_end=_stamp(ee),
                known_start=_stamp(ks),known_end=_stamp(ke),selected=_identity(state),
                area_seconds_squared=(ee-es)*(ke-ks))

def surface(request):
    """Return deterministic compact cells. Inputs outside the window still validate."""
    if type(request) is not dict or request.keys()!=FIELDS:
        raise ValueError("Expected exact surface envelope.")
    pinned=_pinned_dependency(check_disk=True)
    rows=request["revisions"]
    if type(rows) is not list or len(rows)>MAX_ROWS:
        raise ValueError("Revision cap exceeded.")
    es,ee,ks,ke=(_sec(request[k]) for k in ("effective_start","effective_end","known_start","known_end"))
    if ee<es or ke<ks:
        raise ValueError("Reversed window.")
    # Refuse modified dependency, duplicate identity/coordinate, invalid scalar,
    # invalid timestamp even if future or no positive area. No raw text returned.
    pinned.retrieve(rows,request["effective_start"],request["known_start"])
    if len(encode(request))>MAX_INPUT_BYTES:
        raise ValueError("API input budget exceeded.")
    coords=[(r["entity_id"],r["revision_id"],_sec(r["effective_at"]),_sec(r["recorded_at"])) for r in rows]
    # All coordinate events inside the domain; no event at end is included.
    # An event outside either axis may introduce harmless extra cuts; compact
    # cells merge equal identity selections so such cuts do not leak IDs.
    ecut=sorted({es,ee}|{e for _,_,e,_ in coords if es<e<ee})
    kcut=sorted({ks,ke}|{k for _,_,_,k in coords if ks<k<ke})
    if max(len(ecut),len(kcut))>MAX_AXIS_BOUNDARIES:
        raise ValueError("Boundary cap exceeded.")
    n=(len(ecut)-1)*(len(kcut)-1)
    if n>MAX_ATOMIC_RECTANGLES or n*max(1,len(rows))>MAX_WORK:
        raise ValueError("Atomic work cap exceeded.")
    # If either width is zero, there are no rectangles or probes.
    active={}; finished=[]; probes=0; state_entries=0
    if n:
        for kl,kh in zip(kcut,kcut[1:]):
            strips=[]
            for el,eh in zip(ecut,ecut[1:]):
                state=_select(coords,el,kl)
                # Independent four-corner pinned checks prove constant
                # identity at all integer corners; event-boundary calculus
                # covers all intermediate seconds without dense expansion.
                for e,k in sorted({(el,kl),(eh-1,kl),(el,kh-1),(eh-1,kh-1)}):
                    if _pinned_state(rows,e,k)!=state:
                        raise ValueError("Pinned point-in-time selector mismatch.")
                    probes+=1
                state_entries+=len(state)
                if state_entries>MAX_STATE_ENTRIES:
                    raise ValueError("Atomic state budget exceeded.")
                if strips and strips[-1][1]==el and strips[-1][2]==state:
                    strips[-1]=(strips[-1][0],eh,state)
                else:
                    strips.append((el,eh,state))
            # Extend only identical effective span and identity state across
            # adjacent known slabs. Deterministic horizontal-first cover,
            # not a claim of globally minimum rectangle count.
            nxt={}
            for el,eh,state in strips:
                key=(el,eh,state)
                if key in active:
                    rect=active.pop(key)
                    nxt[key]=(rect[0],rect[1],rect[2],kh)
                else:
                    nxt[key]=(el,eh,kl,kh)
            finished.extend((rect,key[2]) for key,rect in active.items())
            active=nxt
    finished.extend((rect,key[2]) for key,rect in active.items())
    cells=[_make_cell(rect,state) for rect,state in sorted(finished,key=lambda item:(item[0][2],item[0][0],item[0][3],item[0][1],item[1]))]
    area=(ee-es)*(ke-ks)
    if sum(c["area_seconds_squared"] for c in cells)!=area:
        raise ValueError("Area conservation failure.")
    empty=sum(c["area_seconds_squared"] for c in cells if not c["selected"])
    # No raw payload, no unselected entity/revision identity, no future IDs.
    report={k:request[k] for k in sorted(FIELDS-{"revisions"})}
    report.update(schema="pocket-lattice-l04-v3-a/1",pinned_selector_sha256=PINNED_SHA,
                  input_revision_count=len(rows),atomic_rectangles=n,
                  pinned_corner_comparisons=probes,cell_count=len(cells),
                  area_seconds_squared=area,empty_area_seconds_squared=empty,
                  selected_area_seconds_squared=area-empty,cells=cells)
    if len(encode(report))>MAX_OUTPUT_BYTES:
        raise ValueError("Surface output budget exceeded.")
    return report

def lookup(report,effective_at,known_at):
    """Exact lookup into a report returned by surface(); refuse extrapolation."""
    _pinned_dependency(check_disk=True)
    e,k=_sec(effective_at),_sec(known_at)
    if not (_sec(report["effective_start"])<=e<_sec(report["effective_end"])
            and _sec(report["known_start"])<=k<_sec(report["known_end"])):
        raise ValueError("Lookup outside half-open window.")
    matches=[c for c in report["cells"] if c["effective_start"]<=effective_at<c["effective_end"]
             and c["known_start"]<=known_at<c["known_end"]]
    if len(matches)!=1:
        raise ValueError("Surface lookup partition mismatch.")
    return [dict(r) for r in matches[0]["selected"]]

def parse(raw):
    if len(raw)>MAX_INPUT_BYTES:
        raise ValueError("Input byte cap exceeded.")
    pinned=_pinned_dependency(check_disk=True)
    return json.loads(raw.decode("utf-8"),object_pairs_hook=pinned._strict_object,
        parse_constant=pinned._constant,parse_float=pinned._float,parse_int=pinned._integer)

def main():
    try:
        args=sys.argv[1:]
        if args and (len(args)!=3 or args[0]!="--lookup"):
            raise ValueError("Unexpected CLI arguments.")
        request=parse(sys.stdin.buffer.read(MAX_INPUT_BYTES+1))
        report=surface(request)
        if args:
            report={"effective_at":args[1],"known_at":args[2],
                    "selected":lookup(report,args[1],args[2])}
        sys.stdout.buffer.write(encode(report)+b"\n")
        return 0
    except (ValueError,TypeError,RecursionError,OverflowError):
        sys.stderr.write('{"error":{"code":"INVALID_INPUT"}}\n')
        return 2
if __name__=="__main__":
    raise SystemExit(main())
