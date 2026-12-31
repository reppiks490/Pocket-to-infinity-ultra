"""AQ02 V3-A: fixed synthetic chart-export lineage and coarsening audit."""
import csv
import hashlib
import io
import json
import re
import sys
from collections import defaultdict
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

MAX_BYTES = 8*1024*1024
MAX_EXPORTS = 12
MAX_SLOTS = 10000
KINDS = {"time","tick","range","heikin_ashi","brick"}
IDENTIFIER = re.compile(r"[A-Za-z0-9_.:-]{1,64}")
PINS = {
    "aq02_pinned.py": "7bed662bf213713ad81393cc87f10bf79e31b85ab4931162e03295288d421d93",
    "aq03_pinned.py": "40fd76151d3d89ed7b2367b3504d8b8efe23baaf659f52eaf58b80729aaf6a9a",
    "aq04_pinned.py": "2368e6d979282526edcd9e55cf53445d8d3f0ba1ac62f303990356f7e0f54581",
}

class Refusal(ValueError):
    pass

def verify_pins():
    for name, expected in PINS.items():
        if hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest() != expected:
            raise Refusal("pinned_source_mismatch")
def inputs(req):
    if not isinstance(req,dict) or set(req)!={"schema","exports"} or req["schema"]!="AQ02-V3-lineage-1":
        raise Refusal("request_schema")
    xs=req["exports"]
    if not isinstance(xs,list) or not 1<=len(xs)<=MAX_EXPORTS:
        raise Refusal("export_limit")
    ids=set()
    keys={"id","context","kind","timestamp_unit","interval_seconds","window_start","window_end","csv"}
    for x in xs:
        if not isinstance(x,dict) or set(x)!=keys:
            raise Refusal("export_schema")
        for name in ("id","context"):
            if not isinstance(x[name],str) or not IDENTIFIER.fullmatch(x[name]):
                raise Refusal("identifier")
        if x["id"] in ids:
            raise Refusal("duplicate_export_id")
        ids.add(x["id"])
        if not isinstance(x["kind"],str) or x["kind"] not in KINDS:
            raise Refusal("chart_kind")
        if x["timestamp_unit"] not in ("seconds","milliseconds","iso"):
            raise Refusal("timestamp_unit")
        n=x["interval_seconds"]
        if x["kind"]=="time":
            if type(n) is not int or n not in (1,60):
                raise Refusal("interval_seconds")
        elif n is not None:
            raise Refusal("non_time_interval_forbidden")
        if not isinstance(x["csv"],str):
            raise Refusal("csv_schema")
    return xs

def exact(v):
    return str(Fraction(v))

def lineage(req):
    verify_pins()
    # Fixed explicit reviewed producer entrypoints; no dynamic dispatcher.
    import aq02_pinned as shape
    import aq03_pinned as custody
    import aq04_pinned as aggregation
    xs=inputs(req)
    exports=[]; slots=defaultdict(list); mins=set()
    for x in xs:
        identifier,context,kind,unit,seconds=(x[k] for k in ("id","context","kind","timestamp_unit","interval_seconds"))
        start,end=(aggregation.instant(x[k]) for k in ("window_start","window_end"))
        if end<=start or end-start>MAX_SLOTS*60:
            raise Refusal("window_limit")
        if kind=="time" and (start%seconds or end%seconds or (end-start)//seconds>MAX_SLOTS):
            raise Refusal("window_alignment_or_limit")
        raw=x["csv"].encode("utf-8")
        structure=shape.audit_csv(raw,unit)
        reader=csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
        header=next(reader); names=[shape.label(n) for n in header]
        receipts=[]
        if custody.custody(io.BytesIO(raw),[header[names.index(n)] for n in shape.OHLC],128,False,receipts.append):
            raise Refusal("custody_incomplete")
        receipt=receipts[-1]
        if not receipt["logical_complete"] or not receipt["eof_observed"] or receipt["hashed_bytes"]!=len(raw) or receipt["hashed_sha256"]!=hashlib.sha256(raw).hexdigest():
            raise Refusal("custody_mismatch")
        disposition="eligible_declared_time"
        if kind!="time":
            disposition="quarantined_declared_non_time"
        elif structure["classification"] in ("fixed_brick_candidate","ha_open_recurrence_candidate","ha_reference_consistent") or any("raw "+k in names for k in shape.OHLC):
            disposition="quarantined_transformed_shape"
        observed=set()
        if kind=="time":
            for rownum,row in enumerate(reader,2):
                stamp=shape.timestamp(row[names.index("time" if "time" in names else "timestamp")],unit,rownum)
                if stamp%(seconds*1_000_000):
                    raise Refusal("timestamp_alignment")
                t=stamp//1_000_000
                if not start<=t<end:
                    raise Refusal("outside_declared_window")
                observed.add(t)
                values=shape.row_ohlc(row,[names.index(n) for n in shape.OHLC],rownum)
                count=None
                if "observation count" in names:
                    cell=row[names.index("observation count")].strip()
                    if cell:
                        if not re.fullmatch(r"[0-9]{1,15}",cell):
                            raise Refusal("observation_count")
                        count=int(cell)
                if disposition=="eligible_declared_time":
                    slots[(context,seconds,t)].append((values,count,identifier,rownum))
            if disposition=="eligible_declared_time":
                for t in range(start//60*60,(end+59)//60*60,60):
                    mins.add((context,t))
                    if len(mins)>MAX_SLOTS:
                        raise Refusal("comparison_limit")
        exports.append({"id":identifier,"context":context,"kind":kind,"timestamp_unit":unit,
                        "disposition":disposition,"window_start":x["window_start"],"window_end":x["window_end"],
                        "interval_seconds":seconds,"declared_expected_slots":(end-start)//seconds if kind=="time" else None,
                        "declared_observed_unique_slots":len(observed) if kind=="time" else None,
                        "declared_missing_slots":(end-start)//seconds-len(observed) if kind=="time" else None,
                        "structure":structure,"custody":receipt})
    resolved={}; conflicts=[]; duplicates=[]; bad=set()
    for key,observations in sorted(slots.items()):
        context,seconds,t=key
        value_set={v for v,n,i,r in observations}
        known={n for v,n,i,r in observations if n is not None}
        witnesses=[{"export_id":i,"row":r,"ohlc":[exact(d) for d in v],"observation_count":n} for v,n,i,r in observations]
        if len(value_set)!=1 or len(known)>1:
            conflicts.append({"context":context,"interval_seconds":seconds,"timestamp":aggregation.fmt(t),"witnesses":witnesses});bad.add(key)
        else:
            # Unknown counts never become known by an identical-price duplicate.
            v=observations[0][0]
            n=observations[0][1] if all(o[1] is not None for o in observations) else None
            resolved[key]=(v,n)
            if len(observations)>1:
                duplicates.append({"context":context,"interval_seconds":seconds,"timestamp":aggregation.fmt(t),
                                   "witnesses":witnesses,"observation_count_complete":n is not None,
                                   "identical":len({(o[0],o[1]) for o in observations})==1})
    # AQ04 exact coarsening only when every fine interval is independently present and conflict-free.
    def coarsen(t,series):
        outputs=[]
        for idx,stat in enumerate(("first","max","min","last","sum")):
            request={"start":aggregation.fmt(t),"end":aggregation.fmt(t+60),"source_seconds":1,"target_seconds":60,
                     "null_policy":"skip","missing_policy":"reject","observations":[
                     {"timestamp":aggregation.fmt(t+i),"value":r[0][idx] if idx<4 else r[1]} for i,r in enumerate(series)]}
            result=aggregation.aggregate(request)
            if not all(result["summary"]["checks"].values()):
                raise Refusal("coarsening_conservation")
            outputs.append(result["bins"][0][stat] if idx<4 else int(result["bins"][0][stat]) if all(r[1] is not None for r in series) else None)
        return outputs
    comparisons=[]
    for context,t in sorted(mins):
        fine_keys=[(context,1,s) for s in range(t,t+60)]
        coarse_key=(context,60,t)
        missing=[aggregation.fmt(s) for c,n,s in fine_keys if (c,n,s) not in resolved and (c,n,s) not in bad]
        conflicting=[aggregation.fmt(s) for c,n,s in fine_keys if (c,n,s) in bad]
        fine=[resolved[k] for k in fine_keys if k in resolved]
        coarse=resolved.get(coarse_key)
        computed=coarsen(t,fine) if len(fine)==60 else None
        declared=[exact(x) for x in coarse[0]]+[coarse[1]] if coarse is not None else None
        fields=[]
        if conflicting:
            status="fine_conflict"
        elif len(fine)!=60:
            status="fine_incomplete"
        elif coarse_key in bad:
            status="coarse_conflict"
        elif declared is None:
            status="coarse_missing"
        else:
            fields=[key for i,key in enumerate(("open","high","low","close","observation_count")) if computed[i] is not None and declared[i] is not None and computed[i]!=declared[i]]
            if fields:
                status="mismatch"
            elif computed[4] is None or declared[4] is None:
                status="ohlc_match_count_unavailable"
            else:
                status="match"
        comparisons.append({"context":context,"minute_start":aggregation.fmt(t),"minute_end":aggregation.fmt(t+60),
                            "fine_expected":60,"fine_usable":len(fine),"fine_missing_timestamps":missing,
                            "fine_conflicting_timestamps":conflicting,"computed":computed,"declared":declared,
                            "status":status,"mismatched_fields":fields})
    return {"schema":"AQ02-V3-lineage-receipt-1","exports":exports,"duplicates":duplicates,"conflicts":conflicts,
            "minute_comparisons":comparisons,
            "summary":{"exports":len(exports),"quarantined_exports":sum(e["disposition"]!="eligible_declared_time" for e in exports),
                       "identical_duplicate_slots":sum(d["identical"] for d in duplicates),"nonconflicting_duplicate_slots":len(duplicates),"conflicting_slots":len(conflicts),"usable_slots":len(resolved),
                       "genuine_market_prices_verified":False,"raw_tape_reconstructed":False,
                       "profile_or_footprint_ladder_verified":False,"count_semantics":"caller-declared same observation-count meaning per context"},
            "pins":PINS}
def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:
            raise Refusal("duplicate_json_key")
        result[k]=v
    return result
def main():
    try:
        data=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(data)>MAX_BYTES:
            raise Refusal("input_limit")
        result=lineage(json.loads(data.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(Refusal("nonfinite"))))
        rc=0
    except (ValueError,OverflowError,UnicodeError,RecursionError,OSError) as e:
        # Emit only stable refusal messages from reviewed modules, never arbitrary input text.
        stable=type(e).__name__=="Refusal"
        result={"error":str(e) if stable else "invalid_request"}
        rc=2
    print(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False))
    return rc
if __name__=="__main__":
    sys.exit(main())
