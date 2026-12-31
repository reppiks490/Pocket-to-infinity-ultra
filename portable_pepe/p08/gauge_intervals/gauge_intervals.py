"""Exact observed rainfall-gauge increments; no interpolation, reset inference or alerting."""
import re
EPOCH=re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}")
def audit(a):
    if type(a) is not dict or set(a)!={"samples","max_gap_seconds"}:raise ValueError("invalid envelope")
    samples,limit=a["samples"],a["max_gap_seconds"]
    if type(limit) is not int or not 1<=limit<=86400 or type(samples) is not list or not 2<=len(samples)<=4096:raise ValueError("invalid limits")
    last=-1
    for r in samples:
        if type(r) is not dict or set(r)!={"second","epoch","cumulative_micrometres"}:raise ValueError("invalid sample")
        t,e,v=r["second"],r["epoch"],r["cumulative_micrometres"]
        if type(t) is not int or not last<t<=315360000 or type(e) is not str or not EPOCH.fullmatch(e):raise ValueError("invalid time or epoch")
        if v is not None and (type(v) is not int or not 0<=v<=1000000000):raise ValueError("invalid gauge reading")
        last=t
    statuses={k:0 for k in ("observed","gap","missing","epoch_change","decrease")}
    results=[];total=0;valid_time=0
    for x,y in zip(samples,samples[1:]):
        dt=y["second"]-x["second"];p,q=x["cumulative_micrometres"],y["cumulative_micrometres"];delta=None
        if x["epoch"]!=y["epoch"]:status="epoch_change"
        elif p is None or q is None:status="missing"
        elif dt>limit:status="gap"
        elif q<p:status="decrease"
        else:status="observed";delta=q-p;total+=delta;valid_time+=dt
        statuses[status]+=1
        results.append({"start_second":x["second"],"end_second":y["second"],"status":status,"increment_micrometres":delta})
    return {"observed_micrometres":total,"observed_seconds":valid_time,"window_seconds":samples[-1]["second"]-samples[0]["second"],"interval_counts":statuses,"intervals":results,"complete_within_supplied_window":statuses["observed"]==len(results),"scope":"Supplied gauge samples only; no external measurement or hazard claim."}
