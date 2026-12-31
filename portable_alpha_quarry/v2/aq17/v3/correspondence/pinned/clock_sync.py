"""Fixed synthetic capture/annotation metadata clock alignment; no media content."""
import json,re,sys
from fractions import Fraction as F
from media_timing import checked,quantize,timeline,Refusal as TimingRefusal
MAX_BYTES=262144
TB=re.compile(r"[1-9][0-9]{0,8}/[1-9][0-9]{0,8}")
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
class Refusal(ValueError):
    def __init__(self,reason="invalid_request",**details):
        super().__init__(reason);self.details=details
def reject(reason="invalid_request",**details):raise Refusal(reason,**details)
def keys(obj,names):
    if type(obj) is not dict or set(obj)!=set(names):reject()
def identifier(x):
    if type(x) is not str or not ID.fullmatch(x):reject()
    return x
def ticks(x):
    if type(x) is not int or not -10**9<=x<=10**9:reject()
    return x
def tb(x):
    if type(x) is not str or not TB.fullmatch(x):reject()
    return F(x)
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:reject()
        d[k]=v
    return d

def coverage(pieces,clockids,start,end):
    """All interval bounds already in common reference ticks and clipped to window."""
    points=sorted({F(start),F(end)}|{v for _,_,a,b in pieces for v in (a,b)})
    counters={c:{"covered":F(0),"interval_total":F(0)} for c in clockids}
    union=gap=allc=clockex=interex=F(0);regions=[]
    for a,b in zip(points,points[1:]):
        span=b-a
        active=[(c,s) for c,s,x,y in pieces if x<=a and b<=y]
        counts={c:sum(k==c for k,_ in active) for c in clockids}
        clocks=[c for c in clockids if counts[c]]
        n=len(clocks);ni=len(active)
        if n:union+=span
        else:gap+=span
        if n==len(clockids):allc+=span
        clockex+=span*max(0,n-1);interex+=span*max(0,ni-1)
        for c,v in counts.items():
            if v:counters[c]["covered"]+=span
            counters[c]["interval_total"]+=span*v
        regions.append({"start":str(a),"end":str(b),"active_clocks":clocks,
                        "active_segments":[{"clock_id":c,"segment_id":s} for c,s in active]})
    per=[]
    for c,t in counters.items():
        own=[(a,b) for k,_,a,b in pieces if k==c]
        old=timeline(own)
        if F(old["union_covered"])!=t["covered"] or F(old["overlap_excess"])!=t["interval_total"]-t["covered"]:raise RuntimeError("coverage_inconsistency")
        per.append({"clock_id":c,"covered_ticks":str(t["covered"]),"interval_total_ticks":str(t["interval_total"]),
                    "overlap_excess_ticks":str(t["interval_total"]-t["covered"]),"gap_ticks":str(F(end-start)-t["covered"])})
    total=sum((b-a for _,_,a,b in pieces),F(0))
    if union+gap!=end-start or total!=union+interex or sum((v["covered"] for v in counters.values()),F(0))!=union+clockex:
        raise RuntimeError("coverage_inconsistency")
    return {"covered_ticks":str(union),"gap_ticks":str(gap),"all_clocks_covered_ticks":str(allc),
            "clock_overlap_excess_ticks":str(clockex),"interval_overlap_excess_ticks":str(interex),
            "interval_total_ticks":str(total),"per_clock":per,"regions":regions,"conserved":True}

def run(req):
    keys(req,("reference_timebase","window_start","window_end","rounding","clocks"))
    rt=tb(req["reference_timebase"]);start=ticks(req["window_start"]);end=ticks(req["window_end"]);mode=req["rounding"]
    if start>=end or mode not in ("floor","ceil","nearest_even"):reject()
    clocks=req["clocks"]
    if type(clocks) is not list or not 2<=len(clocks)<=8:reject()
    seen=set();clockids=[];result=[];exact=[];rounded=[];segments_count=0
    for c in clocks:
        keys(c,("id","timebase","anchors","segments"))
        cid=identifier(c["id"]);lt=tb(c["timebase"]);anchors=c["anchors"];segments=c["segments"]
        if cid in seen or type(anchors) is not list or not 2<=len(anchors)<=32 or type(segments) is not list:reject()
        seen.add(cid);clockids.append(cid);segments_count+=len(segments)
        if segments_count>128:reject("segment_limit")
        aa=[]
        for a in anchors:
            keys(a,("local","reference"));x,y=ticks(a["local"]),ticks(a["reference"])
            if aa and (x<=aa[-1][0] or y<=aa[-1][1]):reject("nonmonotonic_anchors",clock_id=cid)
            aa.append((x,y))
        x0,y0=aa[0];x1,y1=aa[-1]
        slope=checked(F(y1-y0,x1-x0));offset=checked(F(y0)-slope*x0);nominal=checked(lt/rt)
        drift=checked((slope/nominal-1)*10**6)
        rr=[]
        for x,y in aa:
            modeled=checked(offset+slope*x);residual=checked(F(y)-modeled)
            if residual:reject("inconsistent_anchors",clock_id=cid,local=x,reference=y,predicted_ticks=str(modeled),residual_ticks=str(residual))
            rr.append({"local":x,"reference":y,"predicted_ticks":str(modeled),"residual_ticks":str(residual)})
        sr=[];sids=set()
        for s in segments:
            keys(s,("id","start","end"));sid=identifier(s["id"]);a,b=ticks(s["start"]),ticks(s["end"])
            if sid in sids or not a<b:reject("invalid_segment")
            if a<x0 or b>x1:reject("unsupported_extrapolation",clock_id=cid,segment_id=sid)
            sids.add(sid)
            p,q=checked(offset+slope*a),checked(offset+slope*b)
            x,y=max(p,F(start)),min(q,F(end));duration=q-p
            item={"id":sid,"local_start":a,"local_end":b,"exact_start":str(p),"exact_end":str(q),
                  "exact_duration_ticks":str(duration),"clipped_start":None,"clipped_end":None,"omitted_ticks":str(duration),
                  "rounded_start":None,"rounded_end":None,"start_rounding_residual_seconds":None,"end_rounding_residual_seconds":None,"collapsed":False}
            if x<y:
                qa,qb=quantize(x,mode),quantize(y,mode)
                if not start<=qa<=qb<=end:raise RuntimeError("rounding_inconsistency")
                omitted=checked(duration-(y-x))
                item.update({"clipped_start":str(x),"clipped_end":str(y),"omitted_ticks":str(omitted),
                             "rounded_start":qa,"rounded_end":qb,"start_rounding_residual_seconds":str(checked((F(qa)-x)*rt)),
                             "end_rounding_residual_seconds":str(checked((F(qb)-y)*rt)),"collapsed":qa==qb})
                exact.append((cid,sid,x,y))
                if qa<qb:rounded.append((cid,sid,F(qa),F(qb)))
            sr.append(item)
        result.append({"id":cid,"local_timebase_seconds_per_tick":str(lt),"nominal_slope":str(nominal),
                       "slope":str(slope),"offset_ticks":str(offset),"offset_seconds":str(checked(offset*rt)),
                       "drift_ppm":str(drift),"supported_local_domain":[x0,x1],"anchors":rr,"segments":sr})
    raw=coverage(exact,clockids,start,end);qr=coverage(rounded,clockids,start,end)
    return {"schema":"aq17.synthetic-clock-sync.v1","reference_timebase_seconds_per_tick":str(rt),
            "window_start":start,"window_end":end,"rounding":mode,"clocks":result,
            "exact_coverage":raw,"rounded_coverage":qr,
            "coverage_change_ticks":str(F(qr["covered_ticks"])-F(raw["covered_ticks"])),
            "scope":"synthetic exact affine calibration inside supplied anchor domains; no content or resampling"}

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:reject("input_limit")
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:reject())
        print(json.dumps(run(req),ensure_ascii=True,sort_keys=True,separators=(",",":")));return 0
    except Refusal as e:
        print(json.dumps({"error":str(e),**e.details},sort_keys=True,separators=(",",":")));return 2
    except (ValueError,TypeError,UnicodeError,RecursionError,ArithmeticError,TimingRefusal):
        print('{"error":"invalid_request"}');return 2
    except RuntimeError:
        print('{"error":"internal_inconsistency"}');return 3
if __name__=="__main__":sys.exit(main())
