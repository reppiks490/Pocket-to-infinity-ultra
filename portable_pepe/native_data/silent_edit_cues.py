"""Map caller-supplied original silent cues through explicitly selected and reordered cuts."""
import json,re
ID=re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}")
def ident(s):
    if type(s) is not str or not ID.fullmatch(s):raise ValueError("invalid ID")
    return s
def span(row,keys):
    if type(row) is not dict or set(row)!=keys:raise ValueError("invalid row")
    a,b=row["start_ms"],row["end_ms"]
    if type(a) is not int or type(b) is not int or not 0<=a<b<=86400000:raise ValueError("invalid span")
    return a,b
def remap(a):
    if type(a) is not dict or set(a)!={"clips","cues"}:raise ValueError("invalid envelope")
    clips,cues=a["clips"],a["cues"]
    if type(clips) is not list or not 1<=len(clips)<=128 or type(cues) is not list or len(cues)>512:raise ValueError("row limits")
    names=set();last=0
    for row in cues:
        x,y=span(row,{"id","start_ms","end_ms","text"});name=ident(row["id"]);t=row["text"]
        if name in names or x<last or type(t) is not str or not t.strip() or len(t.encode("utf-8","strict"))>1024:raise ValueError("invalid cue")
        names.add(name);last=y
    names=set();cursor=0;result=[];timeline=[];covered=0
    for clip in clips:
        x,y=span(clip,{"id","start_ms","end_ms"});name=ident(clip["id"])
        if name in names or cursor+y-x>86400000:raise ValueError("clip limit")
        names.add(name);timeline.append({"id":name,"source_start_ms":x,"source_end_ms":y,"edit_start_ms":cursor,"edit_end_ms":cursor+y-x})
        for cue in cues:
            start=max(x,cue["start_ms"]);end=min(y,cue["end_ms"])
            if start<end:
                covered+=end-start
                result.append({"clip_id":name,"cue_id":cue["id"],"source_start_ms":start,"source_end_ms":end,"start_ms":cursor+start-x,"end_ms":cursor+end-x,"text":cue["text"]})
                if len(result)>4096:raise ValueError("segment limit")
        cursor+=y-x
    out={"duration_ms":cursor,"captioned_ms":covered,"uncovered_ms":cursor-covered,"timeline":timeline,"cues":result,"scope":"original silent metadata only; source selections may repeat; no media processing"}
    if len(json.dumps(out,ensure_ascii=True,separators=(",",":")))>1048576:raise ValueError("output byte limit")
    return out
