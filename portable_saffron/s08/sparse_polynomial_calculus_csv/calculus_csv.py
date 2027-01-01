"""Canonical typed inert CSV for exact sparse formal polynomial calculus."""
import csv,io,json,sys
from polynomial_calculus import load
from sparse_calculus import sparse,STATES
from calculus_display import SCALARS
FIELDS=("kind","id","degree","detail","present","raw","state","exact","known_subtotal","full","unknown_degrees","required_weights","weight","display","residual","available")
META=("bounds","places","mode","scope","integral_reconciliation")
MAX_ROWS=5+5+5+32+31+33+32
def dump(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False)
def rows(d):
    r=sparse(d)
    for k in META:yield dict(kind="summary",id=k,detail=r[k])
    for k in STATES:yield dict(kind="state",state=k,detail=r["counts"][k])
    for k in SCALARS:
        f=r["functionals"][k];v=r["metrics"][k] or {}
        yield dict(kind="functional",id=k,known_subtotal=f["known_subtotal"],full=f["full"],unknown_degrees=f["unknown_influential_degrees"],required_weights=f["required_nonzero_weights"],display=v.get("display"),residual=v.get("display_minus_exact"),available=f["full"] is not None)
    for x,v in zip(r["input_records"],r["coefficient_display"]["coefficients"]):
        v=v or {};yield dict(kind="coefficient",degree=x["degree"],present=x["present"],raw=x["raw"],state=x["state"],exact=x["coefficient"],display=v.get("display"),residual=v.get("display_minus_exact"),available=x["coefficient"] is not None)
    for k in ("derivative","primitive_zero_constant"):
        for i,(x,v) in enumerate(zip(r[k],r["coefficient_display"][k])):
            v=v or {};yield dict(kind=k,degree=i,exact=x,display=v.get("display"),residual=v.get("display_minus_exact"),available=x is not None)
    for x in r["integral_terms"]:
        v=x["display"] or {};yield dict(kind="integral_term",degree=x["degree"],weight=x["weight"],exact=x["exact"],display=v.get("display"),residual=v.get("display_minus_exact"),available=x["exact"] is not None)
def export(d):
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\r\n");w.writerow(FIELDS)
    for r in rows(d):
        vals=[dump(r.get(k)) for k in FIELDS]
        if any(len(v)>4096 for v in vals):raise ValueError("cell limit")
        w.writerow(vals)
    return s.getvalue()
def read_rows(s):
    if not isinstance(s,str) or len(s)>14_000_000:raise ValueError("CSV size")
    r=csv.reader(io.StringIO(s,newline=""),strict=True)
    if tuple(next(r,[]))!=FIELDS:raise ValueError("columns")
    out=[]
    for row in r:
        if len(row)!=len(FIELDS) or len(out)>=MAX_ROWS or any(len(v)>4096 for v in row):raise ValueError("shape")
        def bad(_):raise ValueError("nonfinite")
        v=[json.loads(x,parse_constant=bad) for x in row]
        if [dump(x) for x in v]!=row:raise ValueError("noncanonical JSON")
        out.append(dict(zip(FIELDS,v)))
    if not 20<=len(out)<=MAX_ROWS:raise ValueError("row count")
    return out
def main():
    try:sys.stdout.buffer.write(export(load(sys.stdin.read(65537))).encode())
    except (ValueError,TypeError,UnicodeError,RecursionError,csv.Error) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
