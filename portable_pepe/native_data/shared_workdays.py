"""Compare explicit project calendars only; no host calendar or network."""
from datetime import date
import csv
import io
import re

def _date(s):
    if type(s) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",s):
        raise ValueError("Invalid date")
    return date.fromisoformat(s)

def _exceptions(xs,start,end):
    if type(xs) is not list or len(xs)>366:
        raise ValueError("Invalid exceptions")
    ds=[_date(s) for s in xs]
    if len(set(ds))!=len(ds) or any(not start<=d<=end for d in ds):
        raise ValueError("Duplicate or out-of-window exception")
    return set(ds)

def compare(a):
    if type(a) is not dict or set(a)!={"start","end","calendars"}:
        raise ValueError("Invalid input")
    start,end=_date(a["start"]),_date(a["end"])
    count=end.toordinal()-start.toordinal()+1
    if not 1<=count<=366:
        raise ValueError("Invalid range")
    cs=a["calendars"]
    if type(cs) is not list or not 2<=len(cs)<=16:
        raise ValueError("Invalid calendar count")
    parsed=[]
    seen=set()
    for c in cs:
        if type(c) is not dict or set(c)!={"id","weekdays","open","closed"}:
            raise ValueError("Invalid calendar")
        id=c["id"]
        if type(id) is not str or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}",id) or id in seen:
            raise ValueError("Invalid or duplicate calendar id")
        seen.add(id)
        w=c["weekdays"]
        if type(w) is not list or any(type(x) is not int or not 1<=x<=7 for x in w) or len(set(w))!=len(w):
            raise ValueError("Invalid weekdays")
        op,cl=_exceptions(c["open"],start,end),_exceptions(c["closed"],start,end)
        if op & cl:
            raise ValueError("Conflicting exceptions")
        parsed.append((id,set(w),op,cl))
    rows=[]
    common=[]
    total={id:0 for id,*_ in parsed}
    for i in range(start.toordinal(),end.toordinal()+1):
        day=date.fromordinal(i)
        statuses=[]
        for id,w,op,cl in parsed:
            if day in op: reason="explicit_open"
            elif day in cl: reason="explicit_closed"
            elif day.isoweekday() in w: reason="weekly_open"
            else: reason="weekly_closed"
            is_open=reason.endswith("_open")
            total[id]+=int(is_open)
            statuses.append({"id":id,"open":is_open,"reason":reason})
        shared=all(s["open"] for s in statuses)
        if shared: common.append(day.isoformat())
        rows.append({"date":day.isoformat(),"shared":shared,"statuses":statuses})
    out=io.StringIO(newline="")
    writer=csv.writer(out,lineterminator="\r\n")
    writer.writerow(["date","shared",*[f"{id}_status" for id,*_ in parsed]])
    for r in rows:
        writer.writerow([r["date"],"yes" if r["shared"] else "no",*[s["reason"] for s in r["statuses"]]])
    return {"shared_dates":common,"shared_count":len(common),"open_counts":total,"days":rows,"csv":out.getvalue()}
