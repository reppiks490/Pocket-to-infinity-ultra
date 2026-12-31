"""Map original silent cue intervals to contiguous storyboard shots."""
import json,sys

def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError()
        result[k]=v
    return result

def clean(s,limit):
    if type(s) is not str or not 1<=len(s)<=limit or not s.strip():raise ValueError()
    s.encode("utf-8","strict")
    return s

def interval(row,keys):
    if type(row) is not dict or set(row)!=keys:raise ValueError()
    start,end=row["start_ms"],row["end_ms"]
    if type(start) is not int or type(end) is not int or not 0<=start<end<=86400000:raise ValueError()
    return start,end

def map_cues(payload):
    if type(payload) is not dict or set(payload)!={"shots","cues"}:raise ValueError()
    shots,cues=payload["shots"],payload["cues"]
    if type(shots) is not list or not 1<=len(shots)<=128 or type(cues) is not list or len(cues)>512:raise ValueError()
    last=0; names=set()
    for s in shots:
        a,b=interval(s,{"id","start_ms","end_ms"})
        name=clean(s["id"],64)
        if a!=last or name in names:raise ValueError()
        last=b;names.add(name)
    duration=last;last=0;names=set()
    for c in cues:
        a,b=interval(c,{"id","start_ms","end_ms","text"})
        name=clean(c["id"],64);clean(c["text"],1024)
        if a<last or b>duration or name in names:raise ValueError()
        last=b;names.add(name)
    out=[];total=0
    for s in shots:
        a,b=s["start_ms"],s["end_ms"];segments=[]
        for c in cues:
            x,y=max(a,c["start_ms"]),min(b,c["end_ms"])
            if x<y:
                total+=y-x
                segments.append({"cue_id":c["id"],"start_ms":x-a,"end_ms":y-a,"text":c["text"],"continues_from_previous":x>c["start_ms"],"continues_into_next":y<c["end_ms"]})
        out.append({"shot_id":s["id"],"start_ms":a,"duration_ms":b-a,"cues":segments})
    return {"duration_ms":duration,"captioned_ms":total,"shots":out,"unit":"milliseconds","interval":"half-open"}

def main():
    try:
        raw=sys.stdin.buffer.read(1048577)
        if len(raw)>1048576:raise ValueError()
        value=map_cues(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique))
        print(json.dumps(value,ensure_ascii=True,separators=(",",":")))
    except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
