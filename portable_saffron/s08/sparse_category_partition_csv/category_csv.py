"""Canonical inert typed CSV of abstract sparse category interval coverage."""
import csv,io,json,sys
from category_partition import load
from sparse_category_partition import sparse,STATES
FIELDS=("kind","side","id","detail","start","end","length","present","raw_label","state","label","left","right","left_state","right_state","category","count","display","independent_display","residual","received_remainder")
META=("domain","domain_length","joint_known_length","match_fraction_given_joint","display_status","places","mode","scope")
MAX_ROWS=len(META)+1+5+12+64+129
def dump(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False)
def rows(d):
    r=sparse(d)
    for k in META:yield dict(kind="summary",id=k,detail=r[k])
    dis=r["display"];summary={k:v for k,v in dis.items() if k!="categories"} if dis else None
    yield dict(kind="summary",id="display_summary",detail=summary)
    dp={x["id"]:x for x in dis["categories"]} if dis else {}
    for x in r["categories"]:
        v=dp.get(x["id"],{})
        yield dict(kind="category",**x,display=v.get("display"),independent_display=v.get("independent_display"),residual=v.get("display_minus_exact"),received_remainder=v.get("received_remainder"))
    for s in ("left","right"):
        for k in STATES:yield dict(kind="state",side=s,state=k,length=r["state_lengths"][s][k],count=r["state_counts"][s][k])
    for x in r["input_records"]:yield dict(kind="record",**x)
    for x in r["segments"]:yield dict(kind="atomic",**x)
def export(d):
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\r\n");w.writerow(FIELDS)
    for row in rows(d):
        cells=[dump(row.get(k)) for k in FIELDS]
        if any(len(x)>4096 for x in cells):raise ValueError("cell bound")
        w.writerow(cells)
    return s.getvalue()
def read_rows(s):
    if not isinstance(s,str) or len(s)>20_000_000:raise ValueError("CSV size")
    r=csv.reader(io.StringIO(s,newline=""),strict=True)
    if tuple(next(r,[]))!=FIELDS:raise ValueError("columns")
    out=[]
    for row in r:
        if len(row)!=len(FIELDS) or len(out)>=MAX_ROWS or any(len(x)>4096 for x in row):raise ValueError("shape")
        def bad(_):raise ValueError("nonfinite")
        v=[json.loads(x,parse_constant=bad) for x in row]
        if [dump(x) for x in v]!=row:raise ValueError("noncanonical JSON")
        out.append(dict(zip(FIELDS,v)))
    if not 27<=len(out)<=MAX_ROWS:raise ValueError("row count")
    return out
def main():
    try:sys.stdout.buffer.write(export(load(sys.stdin.read(65537))).encode())
    except (ValueError,TypeError,UnicodeError,RecursionError,csv.Error) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
