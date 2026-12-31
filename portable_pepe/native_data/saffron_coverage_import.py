"""Reconstruct a typed civil-date coverage receipt from exact S08 CSV schema."""
import csv,io,json,re,sys
from datetime import date
LIMIT=262144
HEADER=["start","end","days","active_ids_json","source_input_sha256"]
CONVENTION="start inclusive, end exclusive; civil Gregorian dates, no elapsed-time or workday assumption"
def day(s):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",s):raise ValueError("invalid date")
    return date.fromisoformat(s)
def reconstruct(raw):
    if len(raw)>LIMIT:raise ValueError("input exceeds 262144 bytes")
    rows=csv.reader(io.StringIO(raw.decode("utf8"),newline=""),strict=True)
    if next(rows,None)!=HEADER:raise ValueError("wrong declared column order or header")
    segments=[];total=covered=overlap=0;digest=None;last=None;last_ids=None
    for row in rows:
        if len(row)!=5 or len(segments)>=129:raise ValueError("invalid field count or segment count")
        start,end,days,encoded,source=row
        if not re.fullmatch(r"[1-9][0-9]{0,3}",days):raise ValueError("noncanonical positive integer days")
        lo,hi=day(start),day(end);dur=(hi-lo).days
        if dur!=int(days) or dur<=0 or (last is not None and lo!=last):raise ValueError("invalid/inconsistent interval")
        if not re.fullmatch(r"[0-9a-f]{64}",source) or (digest is not None and source!=digest):raise ValueError("invalid or mixed source digest")
        ids=json.loads(encoded)
        if type(ids) is not list or len(ids)>64 or any(type(x) is not str or not 1<=len(x)<=128 for x in ids):raise ValueError("expected ordered string list")
        for name in ids:name.encode("utf8")
        if ids!=sorted(set(ids)) or ids==last_ids:raise ValueError("duplicate or noncanonical IDs/segments")
        total+=dur
        if total>3660:raise ValueError("horizon exceeds 3660 days")
        if ids:covered+=dur
        if len(ids)>1:overlap+=dur
        segments.append({"start":start,"end":end,"days":dur,"ids":ids})
        digest=source;last=hi;last_ids=ids
    if not segments:raise ValueError("no segments")
    return {"schema":"saffron-date-coverage-v1","input_sha256":digest,"days":total,
            "covered_days":covered,"overlap_days":overlap,"uncovered_days":total-covered,
            "segments":segments,"convention":CONVENTION}
def main():
    try:x=reconstruct(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,RecursionError,csv.Error) as e:
        print("Invalid input:",e,file=sys.stderr);return 2
    print(json.dumps(x,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
