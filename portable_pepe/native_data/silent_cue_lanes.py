"""Assign original silent cue metadata to a minimal set of nonoverlapping lanes."""
import csv, heapq, io, re
def pack(a):
    if type(a) is not dict or set(a)!={"duration_frames","cues"}:raise ValueError("invalid timeline")
    d,rows=a["duration_frames"],a["cues"]
    if type(d) is not int or not 1<=d<=10**6 or type(rows) is not list or len(rows)>512:raise ValueError("timeline bounds")
    seen=set()
    for r in rows:
        if type(r) is not dict or set(r)!={"id","start","end","text"}:raise ValueError("invalid cue")
        i,s,e,t=r["id"],r["start"],r["end"],r["text"]
        if type(i) is not str or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}",i) or i in seen:raise ValueError("invalid unique cue id")
        if type(s) is not int or type(e) is not int or not 0<=s<e<=d:raise ValueError("invalid half-open cue")
        if type(t) is not str or len(t)>1024 or any(0xd800<=ord(c)<=0xdfff for c in t):raise ValueError("invalid literal cue text")
        seen.add(i)
    busy=[];free=[];count=0;result=[]
    for r in sorted(rows,key=lambda x:(x["start"],x["end"],x["id"])):
        while busy and busy[0][0]<=r["start"]:
            _,lane=heapq.heappop(busy);heapq.heappush(free,lane)
        if free:lane=heapq.heappop(free)
        else:count+=1;lane=count
        heapq.heappush(busy,(r["end"],lane))
        result.append({**r,"lane":lane})
    out=io.StringIO(newline="")
    w=csv.writer(out,lineterminator="\n")
    w.writerow(["id","start_frame","end_frame_exclusive","lane"])
    for r in result:w.writerow([r[k] for k in ("id","start","end","lane")])
    return {"duration_frames":d,"lane_count":count,"assignments":result,"timing_csv":out.getvalue(),"note":"Only original silent metadata; half-open intervals. Cue text retained in JSON, CSV timing only. No actual caption renderer or video/audio output."}
