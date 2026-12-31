"""Compare two explicit-offset half-open intervals on a UTC timeline."""
from datetime import datetime,timezone
import hashlib,json,re,sys
LIMIT=32768
STAMP=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(Z|[+-][0-9]{2}:[0-9]{2})\Z")
def stamp(x):
    m=STAMP.fullmatch(x) if type(x) is str else None
    if not m: raise ValueError("explicit offset YYYY-MM-DDTHH:MM:SSZ or +/-HH:MM required")
    off=m[1]
    if off!="Z":
        h,mn=int(off[1:3]),int(off[4:6])
        if off=="-00:00" or mn>59 or h>14 or (h==14 and mn):raise ValueError("unknown or unsupported offset")
    return datetime.fromisoformat(x)
def unique(items):
    out={}
    for k,v in items:
        if k in out: raise ValueError("duplicate JSON field")
        out[k]=v
    return out
def seconds(d):return d.days*86400+d.seconds
def fmt(d):return d.isoformat(timespec="seconds").replace("+00:00","Z")
def parse_interval(a):
    if type(a) is not dict or set(a)!={"start","end"}: raise ValueError("invalid interval")
    start,end=stamp(a["start"]),stamp(a["end"])
    s,e=start.astimezone(timezone.utc),end.astimezone(timezone.utc)
    if e<=s: raise ValueError("interval must have positive UTC duration")
    return s,e,{"utc_start":fmt(s),"utc_end":fmt(e),"elapsed_seconds":seconds(e-s),
                "wall_label_difference_seconds":seconds(end.replace(tzinfo=None)-start.replace(tzinfo=None))}
def evaluate(raw):
    if len(raw)>LIMIT: raise ValueError("input exceeds 32768 bytes")
    d=json.loads(raw.decode("utf8"),object_pairs_hook=unique)
    if type(d) is not dict or set(d)!={"a","b"}: raise ValueError("expected two intervals a,b")
    s1,e1,a=parse_interval(d["a"]);s2,e2,b=parse_interval(d["b"])
    lo,hi=max(s1,s2),min(e1,e2)
    return {"schema":"saffron-explicit-offset-overlap-v1","input_sha256":hashlib.sha256(raw).hexdigest(),
            "a":a,"b":b,"intersection_seconds":max(0,seconds(hi-lo)),
            "intersection":{"start":fmt(lo),"end":fmt(hi)} if lo<hi else None,
            "convention":"half-open UTC intervals; offsets supplied by caller; wall-label difference is nominal subtraction, not elapsed time or verified zone rules"}
def main():
    try:r=evaluate(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,RecursionError,OverflowError) as exc:
        print(json.dumps({"error":str(exc)}));return 2
    print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
