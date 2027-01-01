"""Fixed supplied-history diagonal point-in-time availability diagnostic."""
import hashlib,json,sys
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l04/query-rectangle/query_rectangle.py",8746,"71051f17f885ab54e19f342b40c35cc4a03e4ec76462fda78fc469b2d3855d3d"),
("portable_lattice/l04/asof-surface/surface.py",9269,"1efcbdeea5b019387ef8bcda032c694b2d68bdde6e3109267483e61994864315"),
("portable_lattice/l04/bitemporal.py",5147,"aee211baa6714029fd29f1aa7c62335d99ccf89831cbafb8b08fec8e9095a3f0"))
MAX_INPUT=2*1024*1024
MAX_OUTPUT=8*1024*1024
MAX_LAG=315537897599
MAX_SEGMENTS=2048
MAX_WORK=2_000_000
WINDOW=("effective_start","effective_end","known_start","known_end")
STATES=("allowed_selected","disallowed_selected","no_selection","outside_domain")
def require(x):
    if not x:raise ValueError("INVALID_FIXED_LAG_AVAILABILITY")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def pins():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel;require(not p.is_symlink())
        with p.open("rb") as f:b=f.read(n+1)
        require(len(b)==n and hashlib.sha256(b).hexdigest()==h);out.append((p,b))
    return out
try:
    p,b=pins()[0];C=ModuleType("_l04_exact_C");C.__file__=str(p)
    exec(compile(b,str(p),"exec",dont_inherit=True),C.__dict__)
except (ValueError,ImportError,OSError,SyntaxError):
    if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
    raise
def exact(x,keys):require(type(x) is dict and set(x)==set(keys))
def at(rows,t,k):
    chosen=max((r for r in rows if r[0]<=t and r[1]<=k),key=lambda r:r[:2],default=None)
    return chosen[2] if chosen else None
def masks(statuses):
    available="".join("0" if s=="outside_domain" else "1" for s in statuses)
    allowed="".join("1" if s=="allowed_selected" else "0" for s in statuses)
    return available,allowed
def audit(req):
    pins();exact(req,("query_request","query_receipt_sha256","effective_start","effective_end","lags_seconds"))
    require(len(canon(req))<=MAX_INPUT)
    q=req["query_request"];h=req["query_receipt_sha256"]
    require(type(h) is str and len(h)==64 and all(c in "0123456789abcdef" for c in h))
    c=C.audit(q);require(sha(c)==h)
    sec=C._SURFACE._sec;stamp=C._SURFACE._stamp
    lo,hi=sec(req["effective_start"]),sec(req["effective_end"]);require(lo<=hi)
    es,ee,ks,ke=(sec(c[k]) for k in WINDOW)
    lags=req["lags_seconds"]
    require(type(lags) is list and 1<=len(lags)<=8 and all(type(x) is int and 0<=x<=MAX_LAG for x in lags) and len(set(lags))==len(lags))
    entity=q["entity_id"];allowed=set(q["allowed_revision_ids"])
    rows=[(sec(r["effective_at"]),sec(r["recorded_at"]),r["revision_id"]) for r in q["surface"]["revisions"] if r["entity_id"]==entity]
    rectangles=[(*[sec(v[k]) for k in WINDOW],v["revision_id"],v["status"]) for v in c["cells"]]
    # Exact discontinuities of the direct selector and C partition on
    # each nominated diagonal, clipped using integer arithmetic first.
    # No generation of t+lag timestamp outside Gregorian domain.
    cuts={lo,hi,es,ee}|{r[0] for r in rows}
    for a,b,d,f,_,_ in rectangles:cuts.update((a,b))
    for lag in lags:
        cuts.update((ks-lag,ke-lag))
        cuts.update(r[1]-lag for r in rows)
        for a,b,d,f,_,_ in rectangles:cuts.update((d-lag,f-lag))
    xs=sorted(x for x in cuts if lo<=x<=hi)
    n=len(xs)-1
    require(0<=n<=MAX_SEGMENTS and n*len(lags)*2*max(1,len(rows)+len(rectangles))<=MAX_WORK)
    def evaluate(t,lag):
        k=t+lag
        if not(es<=t<ee and ks<=k<ke):return "outside_domain"
        r=at(rows,t,k);status="no_selection" if r is None else "allowed_selected" if r in allowed else "disallowed_selected"
        hits=[(rev,st) for a,b,d,f,rev,st in rectangles if a<=t<b and d<=k<f]
        require(hits==[(r,status)])
        return status
    segments=[];probes=0
    totals=[dict.fromkeys(STATES,0) for lag in lags]
    common=partial=outside=common_all=common_any=partial_any=0
    mask_durations={}
    for a,b in zip(xs,xs[1:]):
        dur=b-a;require(dur>0)
        statuses=[]
        for i,lag in enumerate(lags):
            endpoints=[evaluate(t,lag) for t in sorted({a,b-1})]
            probes+=len(endpoints);require(len(set(endpoints))==1)
            s=endpoints[0];statuses.append(s);totals[i][s]+=dur
        av,al=masks(statuses);available=av.count("1")
        if available==len(lags):
            common+=dur
            common_all+=dur*(al.count("1")==len(lags));common_any+=dur*("1" in al)
        elif available:
            partial+=dur;partial_any+=dur*("1" in al)
        else:outside+=dur
        mask_durations[(av,al)]=mask_durations.get((av,al),0)+dur
        # Merge identical visible status vectors; no unselected raw event
        # identities or irrelevant cut points emitted.
        if segments and segments[-1]["statuses"]==statuses:
            segments[-1]["effective_end"]=stamp(b);segments[-1]["duration_seconds"]+=dur
        else:
            segments.append(dict(effective_start=stamp(a),effective_end=stamp(b),duration_seconds=dur,statuses=statuses,
                                 available_mask=av,allowed_mask=al))
    duration=hi-lo
    require(sum(t["duration_seconds"] for t in segments)==duration)
    require(common+partial+outside==duration and all(sum(x.values())==duration for x in totals))
    require(sum(mask_durations.values())==duration and common_all<=common_any<=common and partial_any<=partial)
    for i,t in enumerate(totals):
        require(t["outside_domain"]==sum(v for (a,b),v in mask_durations.items() if a[i]=="0"))
        require(t["allowed_selected"]==sum(v for (a,b),v in mask_durations.items() if b[i]=="1"))
    result=dict(schema="pocket.lattice.l04.fixed_lag_availability.v1",
                scope="Explicit supplied history, fixed nonnegative diagonal lags within declared C rectangle, no inferred lag/source truth or extrapolation.",
                input_sha256=sha(req),query_receipt_sha256=h,effective_start=req["effective_start"],effective_end=req["effective_end"],
                duration_seconds=duration,lags_seconds=lags,
                availability="unavailable_zero_duration" if not duration else "unavailable_no_common_domain" if not common else "complete_common_domain" if common==duration else "partial_common_domain",
                common_domain_duration_seconds=common,partial_domain_duration_seconds=partial,outside_all_duration_seconds=outside,
                common_all_allowed_duration_seconds=common_all,common_any_allowed_duration_seconds=common_any,
                partial_any_observed_allowed_duration_seconds=partial_any,
                per_lag=[dict(lag_seconds=lag,durations=t) for lag,t in zip(lags,totals)],
                mask_durations=[dict(available_mask=a,allowed_mask=b,duration_seconds=v) for (a,b),v in sorted(mask_durations.items())],
                segments=segments,independent_endpoint_probes=probes,
                source_truth_verified=False,lag_inferred=False,extrapolation_performed=False)
    require(len(canon(result))+1<=MAX_OUTPUT);return result
def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        p=C._SURFACE._pinned_dependency(check_disk=True)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=p._strict_object,parse_int=p._integer,parse_float=p._float,parse_constant=p._constant)
        sys.stdout.buffer.write(canon(audit(q))+b"\n");return 0
    except (ValueError,TypeError,KeyError,ImportError,OSError,RecursionError,OverflowError):
        print('{"error":"INVALID_FIXED_LAG_AVAILABILITY"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
