"""Fixed synthetic exact caller-declared event correspondence audit; metadata only."""
import collections,hashlib,json,pathlib,re,sys,types
from fractions import Fraction as F
PARENT="e51eaee80c0dd4df78834bb6d964cb3d572e3204"
PINS={"media_timing.py":"e5903684e0fc25c7fe8b2cbcc3076216cc2240eb260fb3d3472448b55aa11ac2",
      "clock_sync.py":"d74fdf4476882b1023eaae6c79f336eaaaccb2099fc6ec0a7cfcf7195be47e28",
      "piecewise_clock.py":"733186ae73bb83ace29f2199d852b99064bd9e94010a5e0c1b446bb540e20703"}
ORDER=("media_timing.py","clock_sync.py","piecewise_clock.py")
MAX_BYTES=262144
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
class Refusal(ValueError):
    def __init__(self,c="invalid_request",detail=None):self.c=c;self.detail=detail
def fail(c="invalid_request",detail=None):raise Refusal(c,detail)
def compact(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode("ascii")
def sha(x):return hashlib.sha256(compact(x)).hexdigest()
def keys(o,names):
    if type(o) is not dict or set(o)!=set(names):fail()
def identity(v):
    if type(v) is not str or ID.fullmatch(v) is None:fail()
    return v
def ticks(v):
    if type(v) is not int or not -10**9<=v<=10**9:fail()
    return v
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:fail("duplicate_json_key")
        d[k]=v
    return d
def fixed():
    base=pathlib.Path(__file__).resolve().parent/"pinned";raws={}
    for name,digest in PINS.items():
        with (base/name).open("rb") as f:b=f.read(32769)
        if len(b)>32768 or hashlib.sha256(b).hexdigest()!=digest:fail("dependency_pin")
        raws[name]=b
    out={}
    for name in ORDER:
        m=types.ModuleType(name[:-3]);m.__file__=str(base/name);sys.modules[m.__name__]=m
        exec(compile(raws[name],"<reviewed-aq17-"+name+">","exec"),m.__dict__);out[name]=m
    return out["piecewise_clock.py"],out["media_timing.py"]
def endpoint(ref):
    keys(ref,("clock_id","event_id"))
    return identity(ref["clock_id"]),identity(ref["event_id"])
def project(key,eventmap,raw_clocks,report_clocks,ws,we,rt,checked):
    cid,eid=key;indices=[i for i,_ in eventmap.get(key,[])]
    out={"clock_id":cid,"event_id":eid,"candidate_event_indices":indices,"status":"unresolved",
         "reason":None,"local_tick":None,"epoch_id":None,"supporting_segment_ids":[],
         "projected_reference_ticks":None,"projected_reference_seconds":None}
    def no(reason):out["reason"]=reason;return out
    if cid not in raw_clocks:return no("unknown_clock")
    if not indices:return no("missing_event")
    if len(indices)!=1:return no("duplicate_event_id")
    t=eventmap[key][0][1];out["local_tick"]=t
    rc=raw_clocks[cid];rep=report_clocks[cid]
    epochs=rep["epochs"];matching=[e for e in epochs if e["local_domain"][0]<=t<e["local_domain"][1]]
    if len(matching)>1:raise RuntimeError("epoch_overlap_after_B_validation")
    if not matching:
        return no("local_epoch_gap" if epochs[0]["local_domain"][0]<=t<epochs[-1]["local_domain"][1] else "outside_epoch_support")
    er=matching[0];out["epoch_id"]=er["id"]
    slope=F(er["slope"]);offset=F(er["offset_ticks"]);projected=checked(offset+slope*t)
    anchor=next(e for e in rc["epochs"] if e["id"]==er["id"])["anchors"]
    x0,y0=anchor[0]["local"],anchor[0]["reference"];x1,y1=anchor[-1]["local"],anchor[-1]["reference"]
    # Independent affine interpolation of endpoint metadata only; no samples.
    oracle=checked(F(y0)+F(t-x0,x1-x0)*(y1-y0))
    if oracle!=projected or [x0,x1]!=er["local_domain"] or [y0,y1]!=er["reference_domain"]:raise RuntimeError("epoch_projection_oracle_mismatch")
    support=[]
    for s in rep["segments"]:
        for p in s["pieces"]:
            if p["local_start"]<=t<p["local_end"]:
                p0=F(p["exact_start"]);p1=F(p["exact_end"])
                if p["epoch_id"]!=er["id"] or p0!=offset+slope*p["local_start"] or p1!=offset+slope*p["local_end"] or not p0<=projected<p1:
                    raise RuntimeError("B_piece_projection_mismatch")
                support.append(s["id"])
    if not support:return no("outside_declared_support")
    if not F(ws)<=projected<F(we):return no("outside_reference_window")
    out.update(status="projected",reason=None,supporting_segment_ids=sorted(set(support)),
               projected_reference_ticks=str(projected),projected_reference_seconds=str(checked(projected*rt)))
    return out
def audit(req):
    keys(req,("model","events","pairs"))
    events=req["events"];pairs=req["pairs"]
    if type(events) is not list or len(events)>256:fail("event_limit")
    if type(pairs) is not list or not 1<=len(pairs)<=128:fail("pair_limit")
    b,mt=fixed();model=req["model"]
    try:report=b.run(model)
    except b.Refusal as e:fail("model_refused",{"reason":str(e),**e.details})
    except mt.Refusal as e:fail("model_refused",{"reason":str(e)})
    rt=F(report["reference_timebase_seconds_per_tick"]);ws=report["window_start"];we=report["window_end"]
    raw_clocks={c["id"]:c for c in model["clocks"]};report_clocks={c["id"]:c for c in report["clocks"]}
    if set(raw_clocks)!=set(report_clocks):raise RuntimeError("B_clock_identity")
    eventmap={}
    for i,e in enumerate(events):
        keys(e,("clock_id","event_id","local_tick"));key=(identity(e["clock_id"]),identity(e["event_id"]))
        eventmap.setdefault(key,[]).append((i,ticks(e["local_tick"])))
    ids=set();prepared=[];pair_counts=collections.Counter()
    for p in pairs:
        keys(p,("id","left","right","expected_offset_ticks","tolerance_ticks"));pid=identity(p["id"])
        if pid in ids:fail("duplicate_pair_id")
        ids.add(pid);left=endpoint(p["left"]);right=endpoint(p["right"])
        if left[0]==right[0]:fail("same_clock_pair")
        try:exp=mt.parse(p["expected_offset_ticks"]);tol=mt.parse(p["tolerance_ticks"])
        except mt.Refusal as e:fail("offset_or_tolerance_invalid",str(e))
        if tol<0:fail("negative_tolerance")
        pair_counts[(left,right)]+=1;prepared.append((pid,left,right,exp,tol))
    reports=[];memo={};used=set()
    def lookup(k):
        used.update(i for i,_ in eventmap.get(k,[]))
        if k not in memo:memo[k]=project(k,eventmap,raw_clocks,report_clocks,ws,we,rt,mt.checked)
        return memo[k]
    counts={"within_tolerance":0,"outside_tolerance":0,"unresolved":0}
    for pid,left,right,expected,tol in prepared:
        l=lookup(left);r=lookup(right)
        row={"id":pid,"left":l,"right":r,"expected_offset_ticks":str(expected),"tolerance_ticks":str(tol),
             "observed_offset_ticks":None,"residual_ticks":None,"observed_offset_seconds":None,
             "residual_seconds":None,"status":"unresolved","reason":None}
        if pair_counts[(left,right)]>1:row["reason"]="duplicate_correspondence"
        elif l["status"]!="projected" or r["status"]!="projected":row["reason"]="endpoint_unresolved"
        else:
            observed=mt.checked(F(r["projected_reference_ticks"])-F(l["projected_reference_ticks"]))
            residual=mt.checked(observed-expected)
            row.update(observed_offset_ticks=str(observed),residual_ticks=str(residual),
                       observed_offset_seconds=str(mt.checked(observed*rt)),residual_seconds=str(mt.checked(residual*rt)),
                       status="within_tolerance" if abs(residual)<=tol else "outside_tolerance")
        counts[row["status"]]+=1;reports.append(row)
    if sum(counts.values())!=len(pairs):raise RuntimeError("pair_count_conservation")
    return {"schema":"aq17.event-correspondence.v1","source_commit":PARENT,"source_pins":PINS,
       "B_model_invocations":1,"model_sha256":sha(model),"B_model_receipt_sha256":sha(report),
       "input_event_sha256":sha(events),"reference_timebase_seconds_per_tick":str(rt),"window_start":ws,"window_end":we,
       "pairs":reports,"summary":{**counts,"total_pairs":len(pairs),"unreferenced_event_indices":sorted(set(range(len(events)))-used)},
       "scope":"Synthetic point correspondence metadata only, exact caller-declared directed pairs; no nearest match, inferred time, sample/media/content or resampling."}
def main():
    try:
        b=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(b)>MAX_BYTES:fail("input_limit")
        req=json.loads(b.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:fail("nonfinite"))
        o=audit(req);code=0
    except Refusal as e:
        o={"error":e.c}
        if e.detail is not None:o["detail"]=e.detail
        code=2
    except (ValueError,TypeError,UnicodeError,RecursionError,ArithmeticError,OSError,KeyError):o={"error":"invalid_request"};code=2
    except RuntimeError as e:o={"error":"internal_inconsistency","detail":str(e)};code=3
    sys.stdout.buffer.write(compact(o)+b"\n");return code
if __name__=="__main__":sys.exit(main())
