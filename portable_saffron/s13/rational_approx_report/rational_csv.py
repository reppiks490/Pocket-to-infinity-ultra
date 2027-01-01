"""Typed, inert CSV interchange for sparse exact rational representation."""
import json,csv,io,sys
from sparse import evaluate
FIELDS=("kind","id_or_metric","state","raw_json","exact","nearest","lower","upper","error","width","tie","status","candidate","denominator","tolerance_error","metric_json")
def rows(obj):
    r=evaluate(obj)
    for k in ("declared","observed","coverage","max_denominator","declared_tolerance","feasible","infeasible","observed_fraction_feasible"):
        yield {"kind":"summary","id_or_metric":k,"metric_json":r[k]}
    for k,v in r["counts"].items():yield {"kind":"summary","id_or_metric":"count_"+k,"metric_json":v}
    for rec in r["items"]:
        a=rec["approx"] or {};t=rec["tolerance"] or {}
        yield {"kind":"record","id_or_metric":rec["id"],"state":rec["state"],"raw_json":rec.get("raw"),
               "exact":a.get("exact"),"nearest":a.get("nearest"),"lower":a.get("lower"),"upper":a.get("upper"),
               "error":a.get("error"),"width":a.get("bracket_width"),"tie":a.get("tie"),"status":t.get("status"),
               "candidate":t.get("candidate"),"denominator":t.get("denominator"),"tolerance_error":t.get("error")}
def dump(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False)
def export(obj):
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\r\n");w.writerow(FIELDS)
    for r in rows(obj):
        cells=[dump(r.get(k)) for k in FIELDS]
        if any(len(c)>4096 for c in cells):raise ValueError("cell exceeds 4096 encoded characters")
        w.writerow(cells)
    return s.getvalue()
def read_rows(text):
    if len(text)>2_000_000:raise ValueError("CSV too large")
    it=csv.reader(io.StringIO(text,newline=""),strict=True)
    if tuple(next(it,[]))!=FIELDS:raise ValueError("unexpected headers")
    out=[]
    for row in it:
        if len(row)!=len(FIELDS) or len(out)>=77 or any(len(c)>4096 for c in row):raise ValueError("unexpected shape")
        decoded=[json.loads(x) for x in row]
        if [dump(x) for x in decoded]!=row:raise ValueError("noncanonical JSON cell")
        out.append(dict(zip(FIELDS,decoded)))
    return out
if __name__=="__main__":
    try:
        b=sys.stdin.buffer.read(65537)
        if len(b)>65536:raise ValueError("input too long")
        sys.stdout.buffer.write(export(json.loads(b)).encode("utf-8"))
    except (ValueError,csv.Error,UnicodeError,RecursionError) as e:print("invalid input:",e,file=sys.stderr);sys.exit(2)
