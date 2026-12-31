"""Exact UTC coarsening of explicitly timestamped observations."""
import datetime as dt
import json
import re
import sys
from decimal import Decimal, InvalidOperation
from fractions import Fraction

MAX_BYTES=8*1024*1024
MAX_ROWS=100000
MAX_BINS=10000
MAX_SECONDS=86400*366
STAMP=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
EPOCH=dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)

class Refusal(ValueError):
    pass

def refuse(reason):
    raise Refusal(reason)

def instant(s):
    if not isinstance(s,str) or not STAMP.fullmatch(s):
        refuse("timestamp_requires_utc_seconds")
    try:
        d=dt.datetime.strptime(s,"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    except ValueError:
        refuse("timestamp_invalid")
    delta=d-EPOCH
    return delta.days*86400+delta.seconds

def fmt(sec):
    d=EPOCH+dt.timedelta(seconds=sec)
    return d.isoformat(timespec="seconds").replace("+00:00","Z")

def rational(v):
    if isinstance(v,bool) or not isinstance(v,(int,Decimal)):
        refuse("numeric_required")
    d=Decimal(v)
    if not d.is_finite():
        refuse("nonfinite")
    sign,digits,exponent=d.as_tuple()
    if len(digits)>50 or abs(exponent)>100:
        refuse("numeric_limit")
    return Fraction(d)

def string(x):
    if x is None:
        return None
    return str(x.numerator) if x.denominator==1 else f"{x.numerator}/{x.denominator}"

def positive_int(n):
    return type(n) is int and 1<=n<=MAX_SECONDS

def aggregate(req):
    keys={"start","end","source_seconds","target_seconds","null_policy","missing_policy","observations"}
    if not isinstance(req,dict) or set(req)!=keys:
        refuse("request_schema")
    src,tgt=req["source_seconds"],req["target_seconds"]
    if not positive_int(src) or not positive_int(tgt):
        refuse("resolution_invalid")
    if tgt<src or tgt%src:
        refuse("resolution_not_coarser_multiple")
    nullp,missp=req["null_policy"],req["missing_policy"]
    if nullp not in ("skip","reject") or missp not in ("count","reject"):
        refuse("policy_invalid")
    start,end=instant(req["start"]),instant(req["end"])
    if end<=start or start%tgt or end%tgt:
        refuse("range_alignment")
    count=(end-start)//tgt
    if count>MAX_BINS:
        refuse("bin_limit")
    rows=req["observations"]
    if not isinstance(rows,list):
        refuse("observations_schema")
    if len(rows)>MAX_ROWS:
        refuse("row_limit")
    bins=[[] for _ in range(count)]
    seen=set(); input_sum=Fraction(0); input_valid=0; input_null=0
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"timestamp","value"}:
            refuse("observation_schema")
        ts=instant(row["timestamp"])
        if ts<start or ts>=end:
            refuse("observation_outside_range")
        if ts%src:
            refuse("source_misalignment")
        if ts in seen:
            refuse("timestamp_duplicate")
        seen.add(ts)
        value=row["value"]
        if value is None:
            if nullp=="reject":
                refuse("null_rejected")
            input_null+=1
        else:
            value=rational(value)
            input_valid+=1;input_sum+=value
        bins[(ts-start)//tgt].append((ts,value))
    expected_per=tgt//src
    expected=count*expected_per
    if missp=="reject" and len(seen)!=expected:
        refuse("missing_rejected")
    out=[]; output_sum=Fraction(0);output_valid=output_missing=output_null=output_observed=0
    for i,group in enumerate(bins):
        valid=sorted((ts,v) for ts,v in group if v is not None)
        vals=[v for _,v in valid]
        total=sum(vals,Fraction(0))
        missing=expected_per-len(group)
        nulls=len(group)-len(vals)
        output_sum+=total;output_valid+=len(vals);output_missing+=missing;output_null+=nulls;output_observed+=len(group)
        begin=start+i*tgt
        out.append({"start":fmt(begin),"end":fmt(begin+tgt),"expected":expected_per,
                    "observed":len(group),"count":len(vals),"null_count":nulls,"missing_count":missing,
                    "sum":string(total) if vals else None,"min":string(min(vals)) if vals else None,
                    "max":string(max(vals)) if vals else None,"mean":string(total/len(vals)) if vals else None,
                    "first":string(vals[0]) if vals else None,"last":string(vals[-1]) if vals else None})
    checks={"sum_exact":output_sum==input_sum,"count_exact":output_valid==input_valid,
            "null_exact":output_null==input_null,"observed_exact":output_observed==len(rows),
            "grid_exact":output_missing+output_observed==expected,"observed_partition_exact":output_valid+output_null==output_observed}
    if not all(checks.values()):
        refuse("conservation_failure")
    return {"bins":out,"source_seconds":src,"target_seconds":tgt,"null_policy":nullp,"missing_policy":missp,
            "summary":{"expected":expected,"observed":len(rows),"count":input_valid,"null_count":input_null,
                       "missing_count":output_missing,"input_sum":string(input_sum),"output_sum":string(output_sum),"checks":checks}}

def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:
            refuse("duplicate_json_key")
        d[k]=v
    return d

def main():
    def emit(v,rc=0):
        print(json.dumps(v,sort_keys=True,separators=(",",":")))
        return rc
    data=sys.stdin.buffer.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:
        return emit({"error":"input_limit"},2)
    try:
        req=json.loads(data.decode("utf-8"),parse_float=Decimal,parse_constant=lambda _:refuse("nonfinite"),object_pairs_hook=unique)
        return emit(aggregate(req))
    except Refusal as e:
        return emit({"error":str(e)},2)
    except (ValueError,UnicodeError,RecursionError,InvalidOperation,OverflowError):
        return emit({"error":"invalid_request"},2)
if __name__=="__main__": sys.exit(main())
