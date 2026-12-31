"""Compare supplied baseline and revised dates for fictional project milestones."""
import datetime,json,re,sys
DATE=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
def day(s):
    if type(s) is not str or not DATE.fullmatch(s):raise ValueError()
    return datetime.date.fromisoformat(s)
def compare(payload):
    if type(payload) is not dict or set(payload)!={"milestones"}:raise ValueError()
    rows=payload["milestones"]
    if type(rows) is not list or not 1<=len(rows)<=512:raise ValueError()
    ids=set();out=[];counts={"later":0,"earlier":0,"unchanged":0,"unplanned":0,"unscheduled":0}
    for r in rows:
        if type(r) is not dict or set(r)!={"id","baseline","revised"}:raise ValueError()
        i=r["id"]
        if type(i) is not str or not i.strip() or len(i)>128 or i in ids:raise ValueError()
        i.encode("utf-8","strict");ids.add(i)
        old=day(r["baseline"]) if r["baseline"] is not None else None
        new=day(r["revised"]) if r["revised"] is not None else None
        if old is None and new is None:raise ValueError()
        d=(new-old).days if old and new else None
        status="unplanned" if old is None else "unscheduled" if new is None else "later" if d>0 else "earlier" if d<0 else "unchanged"
        counts[status]+=1;out.append({**r,"calendar_day_variance":d,"status":status})
    return {"milestones":out,"counts":counts,"unit":"calendar days","comparable":sum(counts[x] for x in ("later","earlier","unchanged"))}
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError()
        out[k]=v
    return out
def main():
    try:
        raw=sys.stdin.buffer.read(1048577)
        if len(raw)>1048576:raise ValueError()
        print(json.dumps(compare(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique)),ensure_ascii=True,separators=(",",":")))
    except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
