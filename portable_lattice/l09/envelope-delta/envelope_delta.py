"""Fixed declared independent scenario capacity-envelope delta."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType
import unicodedata

SOURCE_PINS=(
    ("portable_lattice/l09/capacity-envelope/envelope.py",9560,"787855d000eb5aae2b61aef1f2a330a9ea8aa6397724c2bb4cf3898d1d9eeb89"),
    ("portable_lattice/l09/interval_ledger.py",6380,"8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309"))
ROOT=Path(__file__).resolve().parents[3]

def _hash(b):return hashlib.sha256(b).hexdigest()

def _activate():
    checked=[]
    try:
        for relative,size,pin in SOURCE_PINS:
            p=ROOT/relative
            if p.is_symlink():raise ImportError("pinned_dependency_mismatch")
            with p.open("rb") as source:data=source.read(size+1)
            if len(data)!=size or _hash(data)!=pin:raise ImportError("pinned_dependency_mismatch")
            checked.append((p,data))
    except OSError:
        raise ImportError("pinned_dependency_mismatch") from None
    # The fixed original A has its own literal root SHA/length gate; this
    # preflight verifies both files before A is activated from the SAME bytes.
    p,data=checked[0]
    mod=ModuleType("_lattice_l09_delta_pinned_envelope")
    mod.__file__=str(p)
    exec(compile(data,str(p),"exec",dont_inherit=True),mod.__dict__)
    return mod

try:
    _ENVELOPE=_activate()
except (ImportError,OSError,SyntaxError):
    if __name__=="__main__":
        print('{"error":"pinned_dependency_mismatch"}',file=sys.stderr)
        raise SystemExit(2)
    raise

MAX_INPUT_BYTES=3*1024*1024
MAX_OUTPUT_BYTES=8*1024*1024
MAX_REFINED_SEGMENTS=4096
STATES=("guaranteed_overload","possible_only_overload","no_overload_possible","unknown")
COVERAGE=("both_known","before_known_after_unknown","before_unknown_after_known","both_unknown")

class Refused(ValueError):pass

def require(ok):
    if not ok:raise Refused("invalid_envelope_delta")

def _keys(v,keys):require(type(v) is dict and set(v)==set(keys))
def _hex(v):return type(v) is str and len(v)==64 and all(c in "0123456789abcdef" for c in v)
def _canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
def _sha(v):return _hash(_canon(v))
def _unit(v):
    require(type(v) is str and bool(v.strip()) and len(v)<=128 and len(v.encode("utf-8","strict"))<=128)
    require(not any(unicodedata.category(c) in {"Cc","Cf","Cs","Zl","Zp"} for c in v))
    return v

def _verify(s):
    _keys(s,{"units","request","binding_sha256","receipt_sha256"})
    _keys(s["units"],{"duration","demand"})
    _unit(s["units"]["duration"]);_unit(s["units"]["demand"])
    require(_hex(s["binding_sha256"]) and _hex(s["receipt_sha256"]))
    require(_sha({"units":s["units"],"request":s["request"]})==s["binding_sha256"])
    _keys(s["request"],{"window","intervals","schedule"})
    report=_ENVELOPE.audit(s["request"])
    require(_sha(report)==s["receipt_sha256"])
    require(all(report["conservation"].values()))
    return report

def _coverage(b,a):
    if b is not None and a is not None:return "both_known"
    if b is not None:return "before_known_after_unknown"
    if a is not None:return "before_unknown_after_known"
    return "both_unknown"

def _bound(lo,hi):
    require(lo<=hi)
    return {"min":str(lo),"max":str(hi)}

def _measure(seg,duration):
    load=seg["load"];cap=seg["capacity"]
    require(type(load) is int and load>=0)
    if cap is None:
        require(seg["status"]=="unknown")
        return None
    low,high=cap["min"],cap["max"]
    require(type(low) is int and type(high) is int and 0<=low<=high)
    expected="guaranteed_overload" if load>high else "possible_only_overload" if load>low else "no_overload_possible"
    require(seg["status"]==expected)
    return {"capacity":(low*duration,high*duration),
            "deficit":(max(0,load-high)*duration,max(0,load-low)*duration),
            "unused":(max(0,low-load)*duration,max(0,high-load)*duration)}

def _side_view(seg,duration):
    return {"load":seg["load"],"capacity":seg["capacity"],"status":seg["status"],
            "demand_unit_time":str(seg["load"]*duration)}

def audit(request):
    _keys(request,{"before","after"})
    require(len(_canon(request))<=MAX_INPUT_BYTES)
    binput,ainput=request["before"],request["after"]
    b,a=_verify(binput),_verify(ainput)
    require(binput["units"]==ainput["units"] and b["window"]==a["window"])
    lo,hi=b["window"]
    matrix={s:{t:0 for t in STATES} for s in STATES}
    coverage={k:0 for k in COVERAGE}
    demand={k:[0,0] for k in COVERAGE}
    # Per scenario interval endpoints on exactly the known-known domain.
    sums={side:{k:[0,0] for k in ("capacity","deficit","unused")} for side in ("before","after")}
    differences={k:[0,0] for k in ("capacity","deficit","unused")}
    cells=[];i=j=0;cursor=lo
    bs,as_=b["segments"],a["segments"]
    while cursor<hi:
        require(len(cells)<MAX_REFINED_SEGMENTS)
        require(i<len(bs) and j<len(as_))
        left,right=bs[i],as_[j]
        require(left["start"]<=cursor<left["end"] and right["start"]<=cursor<right["end"])
        stop=min(left["end"],right["end"]);dt=stop-cursor
        require(dt>0 and stop<=hi)
        bmeasure,ameasure=_measure(left,dt),_measure(right,dt)
        cov=_coverage(left["capacity"],right["capacity"])
        coverage[cov]+=dt
        matrix[left["status"]][right["status"]]+=dt
        bl,al=left["load"]*dt,right["load"]*dt
        demand[cov][0]+=bl;demand[cov][1]+=al
        diff={"demand_delta":str(al-bl),"capacity_delta":None,"deficit_delta":None,"unused_delta":None}
        if cov=="both_known":
            require(bmeasure is not None and ameasure is not None)
            for field in ("capacity","deficit","unused"):
                blo,bhi=bmeasure[field];alo,ahi=ameasure[field]
                for side,low,high in (("before",blo,bhi),("after",alo,ahi)):
                    sums[side][field][0]+=low;sums[side][field][1]+=high
                # Difference after minus before, independent scenario capacity
                # choices. Minimum after lower endpoint minus before upper.
                dmin,dmax=alo-bhi,ahi-blo
                differences[field][0]+=dmin;differences[field][1]+=dmax
                diff[field+"_delta"]=_bound(dmin,dmax)
        cells.append({"start":cursor,"end":stop,"duration":dt,"coverage":cov,
                      "before":_side_view(left,dt),"after":_side_view(right,dt),"difference":diff})
        if left["end"]==stop:i+=1
        if right["end"]==stop:j+=1
        cursor=stop
    known=coverage["both_known"];available=known>0
    bknown=coverage["both_known"]+coverage["before_known_after_unknown"]
    aknown=coverage["both_known"]+coverage["before_unknown_after_known"]
    bd=sum(x[0] for x in demand.values());ad=sum(x[1] for x in demand.values())
    checks={"window_partition":sum(coverage.values())==hi-lo==sum(c["duration"] for c in cells),
            "source_segment_exhaustion":i==len(bs) and j==len(as_),
            "matrix_partition":sum(sum(x.values()) for x in matrix.values())==hi-lo,
            "before_status_marginals":all(sum(matrix[s].values())==b["durations"][s] for s in STATES),
            "after_status_marginals":all(sum(matrix[x][s] for x in STATES)==a["durations"][s] for s in STATES),
            "coverage_marginals":bknown==b["durations"]["known"] and aknown==a["durations"]["known"],
            "demand_conservation":bd==int(b["unit_time"]["demand_inside"]) and ad==int(a["unit_time"]["demand_inside"]),
            "known_demand_marginals":demand["both_known"][0]+demand["before_known_after_unknown"][0]==int(b["unit_time"]["known_demand"])
                 and demand["both_known"][1]+demand["before_unknown_after_known"][1]==int(a["unit_time"]["known_demand"]),
            "unknown_demand_marginals":demand["before_unknown_after_known"][0]+demand["both_unknown"][0]==int(b["unit_time"]["unknown_demand"])
                 and demand["before_known_after_unknown"][1]+demand["both_unknown"][1]==int(a["unit_time"]["unknown_demand"]),
            "known_difference_bounds":all(differences[k][0]==sums["after"][k][0]-sums["before"][k][1]
                 and differences[k][1]==sums["after"][k][1]-sums["before"][k][0] for k in differences)}
    if not all(checks.values()):raise RuntimeError("envelope delta conservation")
    known_summary={"duration":known,"bounds_available":available,
                   "demand_delta":str(demand["both_known"][1]-demand["both_known"][0]),
                   "scenario_bounds":{side:{k:_bound(*v) if available else None for k,v in fields.items()} for side,fields in sums.items()},
                   **{k+"_delta":_bound(*v) if available else None for k,v in differences.items()}}
    result={"schema":"pocket.lattice.l09.envelope_delta.v1",
            "scope":"supplied independent declared scenarios; after minus before; no allocation, measurement or source truth",
            "window":[lo,hi],"units":binput["units"],
            "before_receipt_sha256":binput["receipt_sha256"],"after_receipt_sha256":ainput["receipt_sha256"],
            "before_binding_sha256":binput["binding_sha256"],"after_binding_sha256":ainput["binding_sha256"],
            "request_canonical_sha256":_sha(request),
            "transitions_duration":matrix,"coverage_duration":coverage,
            "demand_unit_time_by_coverage":{k:{"before":str(v[0]),"after":str(v[1]),"delta":str(v[1]-v[0])} for k,v in demand.items()},
            "known_known":known_summary,"cells":cells,"refined_cell_count":len(cells),
            "independent_scenario_capacity_assumption":True,
            "sharp_endpoint_witness":{"capacity_delta_min":"before upper, after lower","capacity_delta_max":"before lower, after upper",
                "deficit_delta_min":"before lower, after upper","deficit_delta_max":"before upper, after lower",
                "unused_delta_min":"before upper, after lower","unused_delta_max":"before lower, after upper",
                "scope":"Each endpoint independently attainable over supplied known-known spans; not all simultaneous extrema."},
            "conservation":checks,"actual_capacity_measured":False,"resource_allocation_performed":False,
            "source_completeness_verified":False}
    require(len(_canon(result))+1<=MAX_OUTPUT_BYTES)
    return result

def _pairs(pairs):
    out={}
    for k,v in pairs:require(k not in out);out[k]=v
    return out
def _integer(token):
    require(len(token)<=11 and token!="-0");return int(token)
def _forbidden(_):raise Refused("invalid_envelope_delta")

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1);require(len(raw)<=MAX_INPUT_BYTES)
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_pairs,parse_int=_integer,
                       parse_float=_forbidden,parse_constant=_forbidden)
        output=_canon(audit(req))+b"\n";require(len(output)<=MAX_OUTPUT_BYTES)
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError):
        print('{"error":"invalid_envelope_delta"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(output);return 0

if __name__=="__main__":raise SystemExit(main())
