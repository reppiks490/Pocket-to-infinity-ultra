"""Compute exact frame-index coverage of synthetic silent PCM caption cues."""
from fractions import Fraction
import hashlib,json,sys
LIMIT=65536
def unique(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("duplicate JSON field")
        d[k]=v
    return d
def evaluate(raw):
    if len(raw)>LIMIT:raise ValueError("input exceeds 65536 bytes")
    a=json.loads(raw.decode("utf8"),object_pairs_hook=unique)
    if type(a) is not dict or set(a)!={"frames","sample_rate","cues"}:raise ValueError("expected frames,sample_rate,cues")
    frames,rate,cues=a["frames"],a["sample_rate"],a["cues"]
    if type(frames) is not int or not 1<=frames<=1000000000 or type(rate) is not int or not 1<=rate<=384000:raise ValueError("invalid frame count or sample rate")
    if type(cues) is not list or len(cues)>128:raise ValueError("expected up to 128 cues")
    events={0:0,frames:0};seen=set()
    for row in cues:
        if type(row) is not dict or set(row)!={"id","start_frame","end_frame"}:raise ValueError("invalid cue")
        name,lo,hi=row["id"],row["start_frame"],row["end_frame"]
        if type(name) is not str or not 1<=len(name)<=128 or name in seen:raise ValueError("bad or duplicate cue ID")
        if type(lo) is not int or type(hi) is not int or not 0<=lo<hi<=frames:raise ValueError("invalid cue boundary")
        seen.add(name);events[lo]=events.get(lo,0)+1;events[hi]=events.get(hi,0)-1
    points=sorted(events);active=covered=overlap=0;gaps=[]
    def secs(v):return str(Fraction(v,rate))
    for lo,hi in zip(points,points[1:]):
        active+=events[lo];n=hi-lo
        if active:covered+=n
        else:gaps.append({"start_frame":lo,"end_frame":hi,"start_seconds":secs(lo),"end_seconds":secs(hi)})
        if active>1:overlap+=n
    return {"schema":"saffron-silent-cue-coverage-v1","input_sha256":hashlib.sha256(raw).hexdigest(),
            "frames":frames,"sample_rate":rate,"duration_seconds":secs(frames),"covered_frames":covered,
            "overlap_frames":overlap,"uncovered_frames":frames-covered,
            "covered_seconds":secs(covered),"overlap_seconds":secs(overlap),"uncovered_seconds":secs(frames-covered),"gaps":gaps,
            "convention":"half-open frames; exact rational seconds from caller-supplied silent metadata only, no playback or media decoding"}
def main():
    try:r=evaluate(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,RecursionError) as exc:
        print(json.dumps({"error":str(exc)}));return 2
    print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
