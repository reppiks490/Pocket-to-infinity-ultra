"""Fixed offline declared capacity bounds versus weighted half-open demand."""
from __future__ import annotations
import collections
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType

PINNED_ROOT_SHA256="8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309"
PINNED_ROOT_BYTES=6380

def _load_pinned_root():
    path=Path(__file__).resolve().parent.parent/"interval_ledger.py"
    try:
        with path.open("rb") as source:
            reviewed=source.read(PINNED_ROOT_BYTES+1)
    except OSError:
        raise ImportError("pinned_dependency_mismatch") from None
    if len(reviewed)!=PINNED_ROOT_BYTES or hashlib.sha256(reviewed).hexdigest()!=PINNED_ROOT_SHA256:
        raise ImportError("pinned_dependency_mismatch")
    mod=ModuleType("portable_lattice.l09._capacity_envelope_pinned_interval_ledger")
    mod.__file__=str(path)
    # Only this single literal, exact reviewed source; no caller-chosen code,
    # second read, import-path resolution or cached bytecode.
    exec(compile(reviewed,str(path),"exec"),mod.__dict__)
    return mod

try:
    root=_load_pinned_root()
except ImportError:
    if __name__=="__main__":
        print('{"error":"pinned_dependency_mismatch"}',file=sys.stderr)
        raise SystemExit(2)
    raise

MAX_INTERVALS=root.MAX_INTERVALS
MAX_SPANS=2000
MAX_INPUT_BYTES=root.MAX_BYTES
MAX_OUTPUT_BYTES=8*1024*1024
MAX_WEIGHT=root.MAX_ENDPOINT

class Refused(ValueError):
    pass

def _require(ok):
    if not ok:raise Refused("invalid_capacity_envelope")

def _keys(value,keys):
    _require(type(value) is dict and set(value)==set(keys))

def _nonnegative(value):
    _require(type(value) is int and 0<=value<=MAX_WEIGHT)
    return value

def _canonical(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,
                      separators=(",",":")).encode("ascii")

def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()

def _bound(lo,hi):
    return {"min":str(lo),"max":str(hi)}

def audit(request):
    _keys(request,{"window","intervals","schedule"})
    _require(len(_canonical(request))<=MAX_INPUT_BYTES)
    intervals=request["intervals"]
    _require(type(intervals) is list and len(intervals)<=MAX_INTERVALS)
    weights={};plain=[]
    for row in intervals:
        _keys(row,{"id","start","end","weight"})
        label=root._id(row["id"])
        _require(label not in weights)
        weights[label]=_nonnegative(row["weight"])
        plain.append({k:row[k] for k in ("id","start","end")})
    old=root.analyze(request["window"],plain)
    lo,hi=old["window"]
    _require(all(old["conservation"].values()))
    schedule=request["schedule"]
    _require(type(schedule) is list and len(schedule)<=MAX_SPANS)
    spans=[]
    for row in schedule:
        _keys(row,{"start","end","min_capacity","max_capacity"})
        a,b=root._endpoint(row["start"]),root._endpoint(row["end"])
        lower,upper=_nonnegative(row["min_capacity"]),_nonnegative(row["max_capacity"])
        _require(lo<=a<b<=hi and lower<=upper)
        spans.append((a,b,lower,upper))
    spans.sort()
    _require(all(a[1]<=b[0] for a,b in zip(spans,spans[1:])))
    changes=collections.defaultdict(lambda:[0,0,0])
    changes[lo];changes[hi]
    raw=inside=outside=0
    for entry in old["intervals"]:
        w=weights[entry["id"]]
        raw+=entry["input_duration"]*w
        inside+=entry["inside_duration"]*w
        outside+=entry["outside_duration"]*w
        if entry["inside"] is not None:
            a,b=entry["inside"]
            for t,sign in ((a,1),(b,-1)):
                dx=changes[t];dx[0]+=sign*w;dx[1]+=sign;dx[2]+=sign*(w==0)
    for a,b,lower,upper in spans:changes[a];changes[b]
    points=sorted(changes)
    dur={"window":hi-lo,"known":0,"unknown":0,"guaranteed_overload":0,
         "possible_only_overload":0,"possible_overload":0,"no_overload_possible":0,
         "idle":0,"empty":0,"zero_weight_only":0}
    known_demand=unknown_demand=cap_min=cap_max=def_min=def_max=unused_min=unused_max=0
    load=active=zeros=peak=0;j=0;k=0;segments=[]
    for i,t in enumerate(points):
        dx=changes[t];load+=dx[0];active+=dx[1];zeros+=dx[2]
        if min(load,active,zeros)<0 or zeros>active:
            raise RuntimeError("invalid sweep state")
        if i+1==len(points):break
        stop=points[i+1];dt=stop-t
        while k<len(old["segments"]) and old["segments"][k]["end"]<=t:k+=1
        if not (k<len(old["segments"]) and old["segments"][k]["start"]<=t<stop<=old["segments"][k]["end"]
                and old["segments"][k]["count"]==active):
            raise RuntimeError("unweighted ledger alignment")
        while j<len(spans) and spans[j][1]<=t:j+=1
        cap=spans[j][2:] if j<len(spans) and spans[j][0]<=t<spans[j][1] else None
        dur["idle"]+=dt*(load==0);dur["empty"]+=dt*(active==0)
        dur["zero_weight_only"]+=dt*(load==0 and active>0)
        peak=max(peak,load)
        if cap is None:
            status="unknown";dur["unknown"]+=dt;unknown_demand+=load*dt
            capacity=deficit=unused=None
        else:
            lower,upper=cap
            dur["known"]+=dt;known_demand+=load*dt
            if load>upper:status="guaranteed_overload"
            elif load>lower:status="possible_only_overload"
            else:status="no_overload_possible"
            dur[status]+=dt
            if load>lower:dur["possible_overload"]+=dt
            cm,cx=lower*dt,upper*dt
            dm,dx=max(0,load-upper)*dt,max(0,load-lower)*dt
            um,ux=max(0,lower-load)*dt,max(0,upper-load)*dt
            cap_min+=cm;cap_max+=cx;def_min+=dm;def_max+=dx;unused_min+=um;unused_max+=ux
            capacity={"min":lower,"max":upper};deficit=_bound(dm,dx);unused=_bound(um,ux)
        segments.append({"start":t,"end":stop,"load":load,"active_count":active,
                         "zero_weight_count":zeros,"capacity":capacity,"status":status,
                         "demand_unit_time":str(load*dt),
                         "deficit_unit_time":deficit,"unused_unit_time":unused,
                         "capacity_unit_time":None if cap is None else _bound(cap[0]*dt,cap[1]*dt)})
    checks={"window_partition":dur["known"]+dur["unknown"]==hi-lo,
            "known_status_partition":dur["guaranteed_overload"]+dur["possible_only_overload"]+dur["no_overload_possible"]==dur["known"],
            "possible_superset":dur["guaranteed_overload"]+dur["possible_only_overload"]==dur["possible_overload"],
            "known_span_duration":dur["known"]==sum(b-a for a,b,_,_ in spans),
            "known_capacity_min":cap_min==sum((b-a)*c for a,b,c,_ in spans),
            "known_capacity_max":cap_max==sum((b-a)*c for a,b,_,c in spans),
            "raw_demand_partition":raw==inside+outside,
            "swept_demand_partition":known_demand+unknown_demand==inside,
            "idle_partition":dur["idle"]==dur["empty"]+dur["zero_weight_only"],
            "min_capacity_balance":known_demand+unused_min==cap_min+def_max,
            "max_capacity_balance":known_demand+unused_max==cap_max+def_min,
            "bound_order":0<=def_min<=def_max and 0<=unused_min<=unused_max and 0<=cap_min<=cap_max,
            "terminal_zero":load==active==zeros==0}
    if not all(checks.values()):raise RuntimeError("capacity envelope conservation")
    available=dur["known"]>0
    result={"schema":"pocket.lattice.l09.capacity_envelope.v1",
            "scope":"supplied declared weighted demand and independent per-span capacity bounds only",
            "window":[lo,hi],"durations":dur,"peak_load":peak,
            "known_capacity_bounds_available":available,
            "unit_time":{"demand_raw":str(raw),"demand_inside":str(inside),"demand_outside":str(outside),
                         "known_demand":str(known_demand),"unknown_demand":str(unknown_demand),
                         "capacity":_bound(cap_min,cap_max) if available else None,
                         "deficit":_bound(def_min,def_max) if available else None,
                         "unused":_bound(unused_min,unused_max) if available else None},
            "segments":segments,"conservation":checks,"root_interval_ledger_sha256":_digest(old),
            "request_canonical_sha256":_digest({"window":[lo,hi],
                  "intervals":sorted(intervals,key=lambda r:r["id"]),
                  "schedule":[dict(start=a,end=b,min_capacity=c,max_capacity=d) for a,b,c,d in spans]}),
            "actual_capacity_measured":False,"resource_allocation_performed":False,
            "source_completeness_verified":False}
    _require(len(_canonical(result))+1<=MAX_OUTPUT_BYTES)
    return result

def _pairs(pairs):
    out={}
    for k,v in pairs:
        _require(k not in out);out[k]=v
    return out

def _integer(token):
    _require(len(token)<=11 and token!="-0")
    return int(token)

def _forbidden(_):raise Refused("invalid_capacity_envelope")

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        _require(len(raw)<=MAX_INPUT_BYTES)
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_pairs,
                       parse_int=_integer,parse_float=_forbidden,parse_constant=_forbidden)
        output=_canonical(audit(req))+b"\n"
        _require(len(output)<=MAX_OUTPUT_BYTES)
    except (ValueError,TypeError,RecursionError,OverflowError,KeyError):
        print('{"error":"invalid_capacity_envelope"}',file=sys.stderr)
        return 2
    sys.stdout.buffer.write(output)
    return 0

if __name__=="__main__":raise SystemExit(main())
