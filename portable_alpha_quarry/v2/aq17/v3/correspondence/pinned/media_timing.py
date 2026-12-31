"""Exact offline media cue/segment timing analysis; no media content handled."""
import json
import re
import sys
from fractions import Fraction

MAX_BYTES=1_048_576
MAX_ROWS=500
MAX_BITS=4096
NUMBER=re.compile(r"-?[0-9]{1,12}(?:/[0-9]{1,12}|\.[0-9]{1,12})?")
IDENT=re.compile(r"[A-Za-z0-9_.:-]{1,64}")

class Refusal(ValueError):
    pass

def checked(q):
    if q.numerator.bit_length()>MAX_BITS or q.denominator.bit_length()>MAX_BITS:
        raise Refusal("arithmetic_limit")
    return q

def parse(v):
    if not isinstance(v,str) or not NUMBER.fullmatch(v):
        raise Refusal("rational")
    try:
        q=Fraction(v)
    except (ValueError,ZeroDivisionError):
        raise Refusal("rational") from None
    if abs(q)>10**12:
        raise Refusal("magnitude_limit")
    return q

def sum_exact(values):
    total=Fraction(0)
    for x in values:
        total=checked(total+x)
    return total

def quantize(v,mode):
    low=v.numerator//v.denominator
    rem=v-low
    if mode=="floor":
        return low
    if mode=="ceil":
        return low+int(rem!=0)
    return low+int(rem>Fraction(1,2) or rem==Fraction(1,2) and low%2!=0)

def timeline(intervals):
    """Analyze half-open intervals; reversed/zero intervals excluded from coverage."""
    n=len(intervals)
    valid=sorted((a,b) for a,b in intervals if b>a)
    coverage=Fraction(0); gaps=Fraction(0); overlap=Fraction(0);gap_count=0
    if valid:
        start,end=valid[0]
        coverage=end-start
        for a,b in valid[1:]:
            if a>end:
                gaps=checked(gaps+(a-end));gap_count+=1
                coverage=checked(coverage+(b-a));end=b
            else:
                overlap=checked(overlap+max(Fraction(0),min(b,end)-a))
                if b>end:
                    coverage=checked(coverage+b-end);end=b
    return {"segments":n,"positive_count":len(valid),
            "zero_count":sum(b==a for a,b in intervals),"reversed_count":sum(b<a for a,b in intervals),
            "negative_start_or_end_count":sum(a<0 or b<0 for a,b in intervals),
            "nonmonotonic_start_transitions":sum(b[0]<a[0] for a,b in zip(intervals,intervals[1:])),
            "union_covered":str(coverage),"overlap_excess":str(overlap),"uncovered_gap":str(gaps),"gap_count":gap_count}

def analyze(req):
    if not isinstance(req,dict) or set(req)!={"rate","unit","rounding","segments"}:
        raise Refusal("request")
    rate=parse(req["rate"])
    if not Fraction(1,1000)<=rate<=1000:
        raise Refusal("rate")
    unit,mode=req["unit"],req["rounding"]
    if unit not in ("seconds","frames") or mode not in ("floor","ceil","nearest_even"):
        raise Refusal("settings")
    items=req["segments"]
    if not isinstance(items,list) or not items:
        raise Refusal("segments")
    if len(items)>MAX_ROWS:
        raise Refusal("row_limit")
    ids=set();source=[];quantized=[];results=[]
    durations=[];independent=0;endpoint=0;collapsed=0;residuals=[]
    for row in items:
        if not isinstance(row,dict) or set(row)!={"id","start","end"}:
            raise Refusal("row")
        key=row["id"]
        if not isinstance(key,str) or not IDENT.fullmatch(key) or key in ids:
            raise Refusal("id")
        ids.add(key)
        a,b=parse(row["start"]),parse(row["end"])
        if unit=="frames":
            if a.denominator!=1 or b.denominator!=1:
                raise Refusal("frame_index")
            a,b=checked(a/rate),checked(b/rate)
        fa,fb=checked(a*rate),checked(b*rate)
        qa,qb=quantize(fa,mode),quantize(fb,mode)
        ra,rb=checked(Fraction(qa)/rate-a),checked(Fraction(qb)/rate-b)
        d=checked(fb-fa);qd=quantize(d,mode)
        source.append((a,b));quantized.append((Fraction(qa),Fraction(qb)))
        residuals.extend((abs(ra),abs(rb)))
        if b>a:
            durations.append(d);independent+=qd;endpoint+=qb-qa
            collapsed+=int(qb==qa)
        results.append({"id":key,"start_seconds":str(a),"end_seconds":str(b),
                        "exact_start_frame":str(fa),"exact_end_frame":str(fb),
                        "start_frame":qa,"end_frame":qb,
                        "start_residual_seconds":str(ra),"end_residual_seconds":str(rb),
                        "exact_duration_frames":str(d),"independent_duration_frames":qd,
                        "endpoint_duration_frames":qb-qa})
    total=sum_exact(durations);aggregate=quantize(total,mode)
    source_audit,quantized_audit=timeline(source),timeline(quantized)
    summary={"exact_positive_duration_frames":str(total),"independent_duration_frames":independent,
             "endpoint_duration_frames":endpoint,"aggregate_quantized_frames":aggregate,
             "independent_vs_aggregate_frames":independent-aggregate,
             "duration_rounding_drift_frames":str(checked(Fraction(independent)-total)),
             "endpoint_rounding_drift_frames":str(checked(Fraction(endpoint)-total)),
             "duration_rounding_drift_seconds":str(checked((Fraction(independent)-total)/rate)),
             "endpoint_rounding_drift_seconds":str(checked((Fraction(endpoint)-total)/rate)),
             "union_coverage_change_seconds":str(checked(Fraction(quantized_audit["union_covered"])/rate-Fraction(source_audit["union_covered"]))),
             "overlap_change_seconds":str(checked(Fraction(quantized_audit["overlap_excess"])/rate-Fraction(source_audit["overlap_excess"]))),
             "gap_change_seconds":str(checked(Fraction(quantized_audit["uncovered_gap"])/rate-Fraction(source_audit["uncovered_gap"]))),
             "positive_segments_collapsed":collapsed,"max_abs_endpoint_residual_seconds":str(max(residuals))}
    return {"rate":str(rate),"rounding":mode,"input_unit":unit,"segments":results,
            "source_timeline":source_audit,"quantized_timeline":quantized_audit,"summary":summary,
            "source_timeline_unit":"seconds","quantized_timeline_unit":"frames",
            "scope":"synthetic cue metadata; no media content or SMPTE drop-frame timecode processing"}

def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:
            raise Refusal("request")
        d[k]=v
    return d

def badconstant(_):
    raise Refusal("request")

def main():
    raw=sys.stdin.buffer.read(MAX_BYTES+1)
    try:
        if len(raw)>MAX_BYTES:
            raise Refusal("input_limit")
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=badconstant)
        result=analyze(req)
        status=0
    except Refusal as exc:
        result={"error":str(exc)};status=2
    except (ValueError,UnicodeError,RecursionError,TypeError):
        result={"error":"request"};status=2
    print(json.dumps(result,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":")))
    return status

if __name__=="__main__":sys.exit(main())
