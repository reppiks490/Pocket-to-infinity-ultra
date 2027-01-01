"""Canonical typed inert CSV for the sparse abstract curve comparison."""
import csv,io,json,sys
from curve_difference import load
from sparse_difference import sparse,STATES
FIELDS=("kind","side","detail","present","raw_y","state","x","y","start","end","difference_start","difference_end","signed_area","absolute_area","interior_crossing","signed_display","absolute_display","signed_residual","absolute_residual","display","available")
META=("declared_overlap_status","declared_overlap_start","declared_overlap_end","declared_common_length","known_compared_length","uncovered_common_length","complete_interval","point","full_signed_area","full_absolute_area","full_mean_absolute_difference","places","mode","scope")
KNOWN=("signed_area","absolute_area","mean_absolute_difference","area_reconciliation","metrics","scope")
MAX_ROWS=len(META)+len(KNOWN)+10+64+61
def dump(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False)
def rows(d):
    r=sparse(d);c=r["known_comparison"]
    for k in META:yield dict(kind="summary",state=k,detail=r[k])
    for k in KNOWN:yield dict(kind="known_summary",state=k,detail=c[k])
    for s in ("left","right"):
        for k in STATES:yield dict(kind="state_count",side=s,state=k,detail=r[s+"_counts"][k])
    for x in r["input_records"]:yield dict(kind="knot",**x,available=x["state"]=="observed")
    for x in c["segments"]:
        a,b=(x["display"][k] for k in ("signed_area","absolute_area"))
        yield dict(kind="comparison",**x,signed_display=a["display"],absolute_display=b["display"],signed_residual=a["display_minus_exact"],absolute_residual=b["display_minus_exact"],available=True)
def export(d):
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\r\n");w.writerow(FIELDS)
    for row in rows(d):
        cells=[dump(row.get(k)) for k in FIELDS]
        if any(len(x)>4096 for x in cells):raise ValueError("cell bound")
        w.writerow(cells)
    return s.getvalue()
def read_rows(s):
    if not isinstance(s,str) or len(s)>14_000_000:raise ValueError("CSV size")
    r=csv.reader(io.StringIO(s,newline=""),strict=True)
    if tuple(next(r,[]))!=FIELDS:raise ValueError("columns")
    out=[]
    for row in r:
        if len(row)!=len(FIELDS) or len(out)>=MAX_ROWS or any(len(x)>4096 for x in row):raise ValueError("shape")
        def bad(_):raise ValueError("nonfinite")
        v=[json.loads(x,parse_constant=bad) for x in row]
        if [dump(x) for x in v]!=row:raise ValueError("noncanonical JSON")
        out.append(dict(zip(FIELDS,v)))
    if not len(META)+len(KNOWN)+10+4<=len(out)<=MAX_ROWS:raise ValueError("row count")
    return out
def main():
    try:sys.stdout.buffer.write(export(load(sys.stdin.read(65537))).encode())
    except (ValueError,TypeError,UnicodeError,RecursionError,csv.Error) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
