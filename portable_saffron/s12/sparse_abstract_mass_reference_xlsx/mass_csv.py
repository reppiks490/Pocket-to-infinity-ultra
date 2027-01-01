"""Canonical typed inert CSV for sparse abstract two-axis mass coverage."""
import csv,io,json,sys
from mass_reference import load
from sparse_mass import sparse,STATES
FIELDS=("kind","row","column","detail","present","raw","state","required","observed","known_subtotal","full_total","mass","reference","difference","mass_display","mass_residual","reference_display","reference_residual","difference_display","difference_residual","available")
META=("declared","observed","unavailable","complete","known_subtotal","full_total","reference_status","normalized_half_l1","places","mode","scope")
def dump(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False)
def rows(d):
    r=sparse(d)
    for k in META:yield dict(kind="summary",row=k,detail=r[k])
    for k in STATES:yield dict(kind="state_count",state=k,detail=r["counts"][k])
    for axis in ("row","column"):
        for x in r[axis+"_coverage"]:yield dict(kind="marginal",**{axis:x["id"]},required=x["required"],observed=x["observed"],known_subtotal=x["known_subtotal"],full_total=x["full_total"],available=x["full_total"] is not None)
    for x in r["records"]:
        a,b,c=(x[k] or {} for k in ("mass_display","reference_display","difference_display"))
        yield dict(kind="cell",row=x["row"],column=x["column"],present=x["present"],raw=x["raw"],state=x["state"],mass=x["mass"],reference=x["reference"],difference=x["difference"],mass_display=a.get("display"),mass_residual=a.get("display_minus_exact"),reference_display=b.get("display"),reference_residual=b.get("display_minus_exact"),difference_display=c.get("display"),difference_residual=c.get("display_minus_exact"),available=x["reference"] is not None)
def export(obj):
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\r\n");w.writerow(FIELDS)
    for row in rows(obj):
        cells=[dump(row.get(k)) for k in FIELDS]
        if any(len(x)>4096 for x in cells):raise ValueError("cell bound")
        w.writerow(cells)
    return s.getvalue()
def read_rows(s):
    if not isinstance(s,str) or len(s)>12_000_000:raise ValueError("CSV size")
    r=csv.reader(io.StringIO(s,newline=""),strict=True)
    if tuple(next(r,[]))!=FIELDS:raise ValueError("columns")
    out=[]
    for row in r:
        if len(row)!=len(FIELDS) or len(out)>=96 or any(len(x)>4096 for x in row):raise ValueError("shape")
        def bad(_):raise ValueError("nonfinite")
        v=[json.loads(x,parse_constant=bad) for x in row]
        if [dump(x) for x in v]!=row:raise ValueError("noncanonical JSON")
        out.append(dict(zip(FIELDS,v)))
    if not 19<=len(out)<=96:raise ValueError("row count")
    return out
def main():
    try:sys.stdout.buffer.write(export(load(sys.stdin.read(65537))).encode())
    except (ValueError,TypeError,UnicodeError,RecursionError,csv.Error) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
