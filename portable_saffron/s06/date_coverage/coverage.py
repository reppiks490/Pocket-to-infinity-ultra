"""Date-only half-open project span coverage, overlaps and uncovered gaps."""
from datetime import date
import hashlib,json,re,sys
LIMIT=65536
DATE=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
def day(x):
    if type(x) is not str or not DATE.fullmatch(x): raise ValueError("expected YYYY-MM-DD")
    return date.fromisoformat(x)
def unique(items):
    out={}
    for k,v in items:
        if k in out: raise ValueError("duplicate JSON field")
        out[k]=v
    return out
def evaluate(raw):
    if len(raw)>LIMIT: raise ValueError("input exceeds 65536 bytes")
    a=json.loads(raw.decode("utf8"),object_pairs_hook=unique)
    if type(a) is not dict or set(a)!={"start","end","spans"}: raise ValueError("expected start,end,spans")
    start,end=day(a["start"]),day(a["end"])
    days=(end-start).days
    if not 1<=days<=3660: raise ValueError("horizon must be 1–3660 days")
    spans=a["spans"]
    if type(spans) is not list or len(spans)>64: raise ValueError("expected at most 64 spans")
    seen=set();clipped=[];points={start,end}
    for s in spans:
        if type(s) is not dict or set(s)!={"id","start","end"}: raise ValueError("invalid span")
        name=s["id"]
        if type(name) is not str or not 1<=len(name)<=128 or name in seen: raise ValueError("invalid/duplicate ID")
        seen.add(name)
        first,last=day(s["start"]),day(s["end"])
        if first>=last: raise ValueError("span must have positive duration")
        lo,hi=max(start,first),min(end,last)
        if lo<hi: clipped.append((name,lo,hi));points.update((lo,hi))
    segments=[];covered=overlap=0
    points=sorted(points)
    for lo,hi in zip(points,points[1:]):
        ids=sorted(name for name,first,last in clipped if first<=lo<last)
        duration=(hi-lo).days
        if ids: covered+=duration
        if len(ids)>1: overlap+=duration
        if segments and segments[-1]["ids"]==ids:
            segments[-1]["end"]=hi.isoformat();segments[-1]["days"]+=duration
        else:segments.append({"start":lo.isoformat(),"end":hi.isoformat(),"ids":ids,"days":duration})
    return {"schema":"saffron-date-coverage-v1","input_sha256":hashlib.sha256(raw).hexdigest(),
            "days":days,"covered_days":covered,"overlap_days":overlap,"uncovered_days":days-covered,
            "segments":segments,"convention":"start inclusive, end exclusive; civil Gregorian dates, no elapsed-time or workday assumption"}
def main():
    try:r=evaluate(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,RecursionError) as exc:
        print(json.dumps({"error":str(exc)},ensure_ascii=True));return 2
    print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
