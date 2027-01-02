"""L04-B: fixed-effective-time coherent known-time visibility timeline."""
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from collections import defaultdict

SOURCE_SHA256="aee211baa6714029fd29f1aa7c62335d99ccf89831cbafb8b08fec8e9095a3f0"
SOURCE_BYTES=5147
ORIGIN_L20_SHA256="795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f"
MAX_INPUT_BYTES=1_048_576
MAX_OUTPUT_BYTES=2_097_152
MAX_REVISIONS=512
MAX_EVENT_GROUPS=128
MAX_INTERVAL_STATE_ENTRIES=8192
MAX_INTEGER=(1<<53)-1
STAMP=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
SECOND=dt.timedelta(seconds=1)
MINIMUM=dt.datetime(1,1,1,tzinfo=dt.timezone.utc)


def stable(value):
    return json.dumps(value,ensure_ascii=True,allow_nan=False,sort_keys=True,
                      separators=(",",":")).encode("ascii")


def _digest(value):
    return hashlib.sha256(stable(value)).hexdigest()


def verify_source_pin():
    path=Path(__file__).resolve().parents[1]/"bitemporal.py"
    if (not path.is_file() or path.resolve()!=path or path.stat().st_size!=SOURCE_BYTES or
            hashlib.sha256(path.read_bytes()).hexdigest()!=SOURCE_SHA256):
        raise RuntimeError("pinned L04 source mismatch")
    return SOURCE_SHA256


def _timestamp(value):
    if type(value) is not str or STAMP.fullmatch(value) is None:
        raise ValueError("timestamp must use canonical UTC seconds")
    try:
        return dt.datetime.fromisoformat(value[:-1]+"+00:00")
    except ValueError:
        raise ValueError("invalid calendar instant") from None


def _format(value):
    return value.isoformat(timespec="seconds").removesuffix("+00:00")+"Z"


def _require(condition):
    if not condition:
        raise RuntimeError("L04 oracle or timeline invariant failed")


def _identity(row):
    return {k:row[k] for k in ("entity_id","revision_id","effective_at","recorded_at")}


def _state(best):
    return [_identity(best[e]) for e in sorted(best)]


def _update(best,arrival,effective_at):
    if arrival["effective_at"]>effective_at:
        return
    key=(arrival["effective_at"],arrival["recorded_at"])
    existing=best.get(arrival["entity_id"])
    if existing is None or key>(existing["effective_at"],existing["recorded_at"]):
        best[arrival["entity_id"]]=arrival


def _validate_oracle(r,known,effective,n):
    c=r["counts"]
    _require(r["known_at"]==known and r["effective_at"]==effective and c["input"]==n
             and c["rejected"]==0 and c["selected"]==len(r["selected"])
             and c["input"]==c["selected"]+c["excluded"]+c["superseded"]+c["rejected"]
             and c["excluded"]==c["excluded_effective"]+c["excluded_recorded"]+c["excluded_both"])
    return [_identity(x) for x in r["selected"]]


def _input_budget(revisions):
    # Called only after L04 validates scalar structure and per-value limits.
    encoder=json.JSONEncoder(ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":"))
    total=0
    for chunk in encoder.iterencode(revisions):
        total+=len(chunk)  # ASCII canonical JSON
        if total>MAX_INPUT_BYTES:
            raise ValueError("canonical revision bytes exceed timeline limit")


def timeline(revisions,effective_at,known_start,known_end):
    """Build coherent identity intervals and check them against the exact L04 oracle."""
    begin,end=_timestamp(known_start),_timestamp(known_end)
    _timestamp(effective_at)
    if end<begin:
        raise ValueError("known_end must not precede known_start")
    if type(revisions) is not list or len(revisions)>MAX_REVISIONS:
        raise ValueError("revision count exceeds timeline bound")
    source=verify_source_pin()
    from portable_lattice.l04.bitemporal import retrieve
    # L04 validates the complete batch, including records outside the window and future-effective rows.
    initial_oracle=retrieve(revisions,effective_at,known_start)
    _validate_oracle(initial_oracle,known_start,effective_at,len(revisions))
    _input_budget(revisions)
    groups=defaultdict(list)
    best={}
    for row in revisions:
        if row["recorded_at"]<known_start:
            _update(best,row,effective_at)
        elif row["recorded_at"]<known_end:
            groups[row["recorded_at"]].append(row)
    if len(groups)>MAX_EVENT_GROUPS:
        raise ValueError("arrival group count exceeds timeline bound")

    state=_state(best)
    predecessor_verified=None
    if known_start in groups and begin>MINIMUM:
        prior=_format(begin-SECOND)
        expected=_validate_oracle(retrieve(revisions,effective_at,prior),prior,effective_at,len(revisions))
        _require(stable(expected)==stable(state))
        predecessor_verified=True

    events,intervals=[],[]
    cursor=known_start
    entry_count=0
    counts={"input_revisions":len(revisions),"arrivals_in_window":0,
            "selected_arrivals":0,"eligible_not_selected_arrivals":0,"effective_future_arrivals":0,
            "state_change_events":0}

    def add_interval(lo,hi,selected):
        nonlocal entry_count
        if lo==hi:return
        _require(lo<hi)
        entry_count+=len(selected)
        if entry_count>MAX_INTERVAL_STATE_ENTRIES:
            raise ValueError("interval state entry limit exceeded")
        intervals.append({"known_start":lo,"known_end":hi,"selected":selected,
                          "state_sha256":_digest(selected)})

    for known,arrivals in sorted(groups.items()):
        # Arrival groups are atomic: do not expose provisional states between same-second rows.
        before=state
        for arrival in arrivals:
            _update(best,arrival,effective_at)
        state=_state(best)
        changed=stable(before)!=stable(state)
        if changed:
            add_interval(cursor,known,before)
            cursor=known
            counts["state_change_events"]+=1
        prior={r["entity_id"]:r["revision_id"] for r in before}
        subsequent={r["entity_id"]:r["revision_id"] for r in state}
        changes=[{"entity_id":entity,"before_revision_id":prior.get(entity),
                  "after_revision_id":subsequent.get(entity)}
                 for entity in sorted(set(prior)|set(subsequent))
                 if prior.get(entity)!=subsequent.get(entity)]
        _require(bool(changes)==changed)
        classified=[]
        for arrival in sorted(arrivals,key=lambda r:(r["entity_id"],r["effective_at"],r["revision_id"])):
            kind=("effective_future" if arrival["effective_at"]>effective_at else
                  "selected" if subsequent.get(arrival["entity_id"])==arrival["revision_id"] else
                  "eligible_not_selected")
            counts[kind+"_arrivals"]+=1
            classified.append({**_identity(arrival),"classification":kind})
        counts["arrivals_in_window"]+=len(arrivals)
        events.append({"known_at":known,"arrivals":classified,
                       "selection_changed":changed,"changes":changes})

    add_interval(cursor,known_end,state)
    _require(counts["arrivals_in_window"]==counts["selected_arrivals"]+
             counts["eligible_not_selected_arrivals"]+counts["effective_future_arrivals"])
    if begin<end:
        _require(intervals and intervals[0]["known_start"]==known_start and
                 intervals[-1]["known_end"]==known_end and
                 all(l["known_end"]==r["known_start"] and l["state_sha256"]!=r["state_sha256"]
                     for l,r in zip(intervals,intervals[1:])))
    else:
        _require(not events and not intervals)
    # Independent exact L04 oracle at every in-window event and both adjacent
    # in-window seconds, plus start and last second; deduplicate controls.
    probe_times=set()
    if begin<end:
        last=end-SECOND
        probe_times.update((known_start,_format(last)))
        for known in groups:
            t=_timestamp(known)
            probe_times.add(known)
            if t>begin:probe_times.add(_format(t-SECOND))
            if t<last:probe_times.add(_format(t+SECOND))
    checks=[]
    position=0
    for known in sorted(probe_times):
        while intervals[position]["known_end"]<=known:position+=1
        hit=intervals[position]
        _require(hit["known_start"]<=known<hit["known_end"])
        oracle=initial_oracle if known==known_start else retrieve(revisions,effective_at,known)
        actual=_validate_oracle(oracle,known,effective_at,len(revisions))
        _require(stable(actual)==stable(hit["selected"]))
        checks.append({"known_at":known,"selected_count":len(actual),"state_sha256":_digest(actual)})
    report={"schema":"pocket.lattice.l04b.known_visibility_timeline.v1","observation_only":True,
            "source_completeness_verified":False,"effective_at":effective_at,"known_start":known_start,
            "known_end":known_end,"l04_source_sha256":source,"counts":counts,"intervals":intervals,
            "events":events,"oracle_checks":checks,"oracle_probe_count":len(checks),
            "start_predecessor_verified":predecessor_verified}
    if len(stable(report))>MAX_OUTPUT_BYTES:
        raise ValueError("timeline output byte limit exceeded")
    return report


def _object(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError("duplicate JSON key")
        result[key]=value
    return result


def _int(token):
    if len(token)>17:raise ValueError("numeric token exceeds limit")
    n=int(token)
    if abs(n)>MAX_INTEGER:raise ValueError("integer exceeds portable range")
    return n


def _float(token):
    if len(token)>512:raise ValueError("numeric token exceeds limit")
    n=float(token)
    if not math.isfinite(n):raise ValueError("nonfinite number")
    return n


def _constant(_):
    raise ValueError("nonfinite JSON number")


def decode(raw):
    if type(raw) is not bytes or len(raw)>MAX_INPUT_BYTES:
        raise ValueError("input byte limit exceeded")
    try:
        obj=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_object,
                       parse_int=_int,parse_float=_float,parse_constant=_constant)
    except (ValueError,UnicodeError,RecursionError,OverflowError):
        raise ValueError("invalid JSON input") from None
    if type(obj) is not dict or set(obj)!={"revisions","effective_at","known_start","known_end"}:
        raise ValueError("invalid timeline envelope")
    return obj


def main():
    try:
        result=timeline(**decode(sys.stdin.buffer.read(MAX_INPUT_BYTES+1)))
        payload=stable(result)
    except (ValueError,OverflowError,RecursionError):
        sys.stderr.buffer.write(b'{"error":{"code":"INVALID_INPUT","message":"Expected a valid bounded L04-B request."}}\n')
        return 2
    except (RuntimeError,OSError,ImportError,KeyError,TypeError):
        sys.stderr.buffer.write(b'{"error":{"code":"INTEGRITY_FAILURE","message":"Pinned source or timeline oracle check failed."}}\n')
        return 2
    sys.stdout.buffer.write(payload+b"\n")
    return 0


if __name__=="__main__":raise SystemExit(main())
