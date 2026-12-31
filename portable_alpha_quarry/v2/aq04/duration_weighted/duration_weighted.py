"""Coarsen explicit known interval support into exact duration-weighted UTC bins."""
import datetime as dt
import json
import re
import sys
from decimal import Decimal, InvalidOperation
from fractions import Fraction
MAX_BYTES=8*1024*1024
MAX_INTERVALS=100000
MAX_BINS=10000
MAX_SECONDS=86400*366
STAMP=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
EPOCH=dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)

class Refusal(ValueError):pass
def require(ok,reason):
    if not ok:raise Refusal(reason)
def fields(obj,names,reason):
    require(isinstance(obj,dict) and set(obj)==set(names),reason)
def instant(s):
    require(isinstance(s,str) and STAMP.fullmatch(s) is not None,"timestamp_requires_utc_seconds")
    try:d=dt.datetime.strptime(s,"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    except ValueError:raise Refusal("timestamp_invalid")
    delta=d-EPOCH;return delta.days*86400+delta.seconds
def fmt(sec):
    return (EPOCH+dt.timedelta(seconds=sec)).isoformat(timespec="seconds").replace("+00:00","Z")
def exact(v):
    require(not isinstance(v,bool) and isinstance(v,(int,Decimal)),"known_numeric_value_required")
    d=Decimal(v);require(d.is_finite(),"nonfinite")
    _,digits,exponent=d.as_tuple()
    require(len(digits)<=50 and abs(exponent)<=100,"numeric_limit")
    return Fraction(d)
def repr_fraction(v):
    return str(v.numerator) if v.denominator==1 else f"{v.numerator}/{v.denominator}"
def coarsen(req):
    fields(req,("start","end","target_seconds","value_semantics","coverage_policy","intervals"),"request_schema")
    width=req["target_seconds"]
    require(type(width) is int and 1<=width<=MAX_SECONDS,"resolution_invalid")
    semantics,policy=req["value_semantics"],req["coverage_policy"]
    require(semantics in ("constant","interval_average"),"known_support_semantics_required")
    require(policy in ("report","reject"),"coverage_policy_invalid")
    start,end=instant(req["start"]),instant(req["end"])
    require(end>start and start%width==0 and end%width==0,"range_alignment")
    count=(end-start)//width
    require(count<=MAX_BINS,"bin_limit")
    items=req["intervals"]
    require(isinstance(items,list),"intervals_schema")
    require(len(items)<=MAX_INTERVALS,"interval_limit")
    rows=[]
    for item in items:
        fields(item,("start","end","value"),"interval_schema")
        a,b=instant(item["start"]),instant(item["end"])
        require(b>a,"interval_duration_invalid")
        require(start<=a<b<=end,"interval_outside_range")
        k=(a-start)//width
        require((b-1-start)//width==k,"interval_straddles_target_boundary")
        v=exact(item["value"])
        rows.append((a,b,k,v))
    rows.sort(key=lambda r:r[0])
    require(all(rows[i][0]>=rows[i-1][1] for i in range(1,len(rows))),"interval_overlap")
    # Nonoverlapping known support only; no implicit interval extension.
    durations=[0]*count;counts=[0]*count;sums=[Fraction(0) for _ in range(count)]
    total_seconds=0;total_value_seconds=Fraction(0)
    for a,b,k,v in rows:
        seconds=b-a;area=v*seconds
        durations[k]+=seconds;counts[k]+=1;sums[k]+=area
        total_seconds+=seconds;total_value_seconds+=area
    uncovered=end-start-total_seconds
    if policy=="reject":require(uncovered==0,"uncovered_duration_rejected")
    out=[]
    for k in range(count):
        covered=durations[k];a=start+k*width
        out.append({"start":fmt(a),"end":fmt(a+width),"duration_seconds":width,
                    "covered_seconds":covered,"uncovered_seconds":width-covered,
                    "interval_count":counts[k],"value_seconds":repr_fraction(sums[k]),
                    "covered_duration_mean":repr_fraction(sums[k]/covered) if covered else None})
    checks={"covered_seconds_exact":sum(durations)==total_seconds,
            "interval_count_exact":sum(counts)==len(rows),
            "value_seconds_exact":sum(sums,Fraction(0))==total_value_seconds,
            "duration_partition_exact":sum(b["covered_seconds"]+b["uncovered_seconds"] for b in out)==end-start,
            "no_overcoverage":all(0<=d<=width for d in durations)}
    require(all(checks.values()),"conservation_failure")
    return {"target_seconds":width,"value_semantics":semantics,"coverage_policy":policy,"bins":out,
            "summary":{"duration_seconds":end-start,"covered_seconds":total_seconds,
                       "uncovered_seconds":uncovered,"interval_count":len(rows),
                       "value_seconds":repr_fraction(total_value_seconds),
                       "covered_duration_mean":repr_fraction(total_value_seconds/total_seconds) if total_seconds else None,
                       "checks":checks}}

def unique(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,"duplicate_json_key");d[k]=v
    return d
def main():
    def emit(v,rc=0):
        print(json.dumps(v,sort_keys=True,separators=(",",":")));return rc
    raw=sys.stdin.buffer.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:return emit({"error":"input_limit"},2)
    try:return emit(coarsen(json.loads(raw.decode("utf-8"),parse_float=Decimal,parse_constant=lambda _:(_ for _ in ()).throw(Refusal("nonfinite")),object_pairs_hook=unique)))
    except Refusal as e:return emit({"error":str(e)},2)
    except (ValueError,TypeError,UnicodeError,RecursionError,InvalidOperation,OverflowError):return emit({"error":"invalid_request"},2)
if __name__=="__main__":sys.exit(main())
