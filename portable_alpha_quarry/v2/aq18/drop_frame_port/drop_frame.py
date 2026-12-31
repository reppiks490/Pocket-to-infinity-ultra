"""Strict offline full-frame drop-frame index/label metadata conversion."""
import json,re,sys
RATES={"30000/1001":(30,2),"60000/1001":(60,4)}
PATTERN=re.compile(r"([0-9]{2}):([0-9]{2}):([0-9]{2});([0-9]{2})")
MAX_BYTES=262144
def minute_start(minute,n,d):
    return (minute*60*n)-d*(minute-minute//10)+(d if minute%10 else 0)
# minute_start returns nominal index minus prior skipped labels, including current minute skip cancellation.
def label_to_frame(label,n,d):
    if type(label) is not str:raise ValueError()
    m=PATTERN.fullmatch(label)
    if m is None:raise ValueError()
    h,mm,s,f=map(int,m.groups())
    if h>=24 or mm>=60 or s>=60 or f>=n or (mm%10 and s==0 and f<d):raise ValueError()
    minute=h*60+mm
    return (minute*60+s)*n+f-d*(minute-minute//10)
def frame_to_label(index,n,d):
    if type(index) is not int or not 0<=index<minute_start(1440,n,d):raise ValueError()
    # Binary search the legal starting index of the containing minute.
    lo,hi=0,1440
    while hi-lo>1:
        mid=(lo+hi)//2
        if minute_start(mid,n,d)<=index:lo=mid
        else:hi=mid
    h,mm=divmod(lo,60)
    within=index-minute_start(lo,n,d)+(d if mm%10 else 0)
    s,f=divmod(within,n)
    return f"{h:02}:{mm:02}:{s:02};{f:02}"
def convert(req):
    if type(req) is not dict or set(req) not in ({"rate","frames"},{"rate","labels"}):raise ValueError()
    rate=req["rate"]
    if type(rate) is not str or rate not in RATES:raise ValueError()
    n,d=RATES[rate]
    frames="frames" in req
    values=req["frames" if frames else "labels"]
    if type(values) is not list or not 1<=len(values)<=4096:raise ValueError()
    items=[]
    for item in values:
        if frames: index,label=item,frame_to_label(item,n,d)
        else: index,label=label_to_frame(item,n,d),item
        items.append({"frame":index,"label":label})
    return {"rate":rate,"day_frames":minute_start(1440,n,d),"items":items}
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError()
        out[k]=v
    return out
def reject(_):raise ValueError()
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:raise ValueError()
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=reject)
        print(json.dumps(convert(req),separators=(",",":")));return 0
    except (ValueError,TypeError,RecursionError,UnicodeError):
        print('{"error":"invalid_request"}');return 2
if __name__=="__main__":sys.exit(main())
