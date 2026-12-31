"""Export a validated Saffron S06 coverage receipt as inert UTF-8 CSV."""
import csv,io,json,re,sys
from datetime import date
LIMIT=262144
FIELDS={"schema","input_sha256","days","covered_days","overlap_days","uncovered_days","segments","convention"}
CONVENTION="start inclusive, end exclusive; civil Gregorian dates, no elapsed-time or workday assumption"
def unique(items):
    out={}
    for k,v in items:
        if k in out: raise ValueError("duplicate JSON field")
        out[k]=v
    return out
def day(s):
    if type(s) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",s):raise ValueError("bad ISO date")
    return date.fromisoformat(s)
def export(raw):
    if len(raw)>LIMIT:raise ValueError("input exceeds 262144 bytes")
    d=json.loads(raw.decode("utf8"),object_pairs_hook=unique)
    if type(d) is not dict or set(d)!=FIELDS or d["schema"]!="saffron-date-coverage-v1" or d["convention"]!=CONVENTION:raise ValueError("unexpected receipt schema")
    digest=d["input_sha256"]
    if type(digest) is not str or not re.fullmatch(r"[0-9a-f]{64}",digest):raise ValueError("invalid source digest")
    for name in ("days","covered_days","overlap_days","uncovered_days"):
        if type(d[name]) is not int or not 0<=d[name]<=3660:raise ValueError("invalid day count")
    segments=d["segments"]
    if type(segments) is not list or not 1<=len(segments)<=129:raise ValueError("invalid segment count")
    buf=io.StringIO(newline="");w=csv.writer(buf,lineterminator="\r\n")
    w.writerow(["start","end","days","active_ids_json","source_input_sha256"])
    last=None;prior_ids=None;total=covered=overlap=0
    for row in segments:
        if type(row) is not dict or set(row)!={"start","end","days","ids"}:raise ValueError("invalid segment")
        start,end=day(row["start"]),day(row["end"]);duration=(end-start).days
        if duration<=0 or type(row["days"]) is not int or row["days"]!=duration or (last is not None and start!=last):raise ValueError("invalid duration or noncontiguous segment")
        ids=row["ids"]
        if type(ids) is not list or len(ids)>64 or any(type(x) is not str or not 1<=len(x)<=128 for x in ids):raise ValueError("invalid IDs")
        if ids!=sorted(set(ids)) or prior_ids==ids:raise ValueError("noncanonical IDs or adjacent duplicate segment")
        total+=duration
        if ids:covered+=duration
        if len(ids)>1:overlap+=duration
        w.writerow([start.isoformat(),end.isoformat(),duration,json.dumps(ids,ensure_ascii=False,separators=(",",":")),digest])
        last=end;prior_ids=ids
    if (total,covered,overlap,total-covered)!=(d["days"],d["covered_days"],d["overlap_days"],d["uncovered_days"]):raise ValueError("summary disagrees with segments")
    return buf.getvalue().encode("utf8")
def main():
    try:out=export(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,RecursionError) as exc:
        print("Invalid input:",exc,file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
