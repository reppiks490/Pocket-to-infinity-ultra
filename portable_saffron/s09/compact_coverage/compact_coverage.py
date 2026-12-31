"""Compact a validated specific civil-date coverage receipt without changing data."""
import json,re,sys
from datetime import date
IN_LIMIT=1048576
OUT_LIMIT=262144
FIELDS={"schema","input_sha256","days","covered_days","overlap_days","uncovered_days","segments","convention"}
CONVENTION="start inclusive, end exclusive; civil Gregorian dates, no elapsed-time or workday assumption"
def unique(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("duplicate object key")
        d[k]=v
    return d
def day(v):
    if type(v) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",v):raise ValueError("bad date")
    return date.fromisoformat(v)
def compact(raw):
    if len(raw)>IN_LIMIT:raise ValueError("input exceeds 1048576 bytes")
    d=json.loads(raw.decode("utf8"),object_pairs_hook=unique)
    if type(d) is not dict or set(d)!=FIELDS or d["schema"]!="saffron-date-coverage-v1" or d["convention"]!=CONVENTION:raise ValueError("unexpected receipt schema")
    if type(d["input_sha256"]) is not str or not re.fullmatch(r"[0-9a-f]{64}",d["input_sha256"]):raise ValueError("bad input digest label")
    for k in ("days","covered_days","overlap_days","uncovered_days"):
        if type(d[k]) is not int or not 0<=d[k]<=3660:raise ValueError("bad day count")
    seg=d["segments"]
    if type(seg) is not list or not 1<=len(seg)<=129:raise ValueError("bad segments")
    total=covered=overlap=0;last=None;prior_ids=None
    seen=set();closed=set()
    for row in seg:
        if type(row) is not dict or set(row)!={"start","end","days","ids"}:raise ValueError("bad segment")
        start,end=day(row["start"]),day(row["end"])
        dur=(end-start).days
        if type(row["days"]) is not int or row["days"]!=dur or dur<=0 or (last is not None and start!=last):raise ValueError("invalid or discontinuous segment")
        ids=row["ids"]
        if type(ids) is not list or len(ids)>64 or any(type(i) is not str or not 1<=len(i)<=128 for i in ids):raise ValueError("invalid ID list")
        if ids!=sorted(set(ids)) or ids==prior_ids:raise ValueError("noncanonical repeated IDs or segment")
        active=set(ids)
        if active & closed:raise ValueError("span ID reappears after its interval ended")
        seen.update(active)
        if len(seen)>64:raise ValueError("receipt contains more than 64 distinct span IDs")
        if prior_ids is not None:closed.update(set(prior_ids)-active)
        total+=dur;covered+=dur if ids else 0;overlap+=dur if len(ids)>1 else 0
        last=end;prior_ids=ids
    if (total,covered,overlap,total-covered)!=(d["days"],d["covered_days"],d["overlap_days"],d["uncovered_days"]):raise ValueError("incorrect summary")
    out=json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf8")
    if len(out)>OUT_LIMIT:raise ValueError("compact output exceeds 262144 bytes")
    return out
def main():
    try:out=compact(sys.stdin.buffer.read(IN_LIMIT+1))
    except (ValueError,UnicodeError,RecursionError) as exc:
        print("Invalid input:",exc,file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
