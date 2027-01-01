"""Inert canonical JSON-cell CSV for sparse formal polynomial product."""
import csv,io,json,sys
from polynomial_product import load
from sparse_product import sparse,STATES
FIELDS=("kind","side","degree","detail","present","raw","state","exact","required_terms","observed_terms","missing_terms","known_sum","complete","full_exact","display","residual")
META=("left_length","right_length","coefficient_count","complete","complete_coefficient_count","required_terms","observed_terms","places","mode","full_degree","scope")
def dump(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False)
def rows(obj):
    r=sparse(obj)
    for k in META:yield dict(kind="summary",side=k,detail=r[k])
    for side in ("left","right"):
        for k in STATES:yield dict(kind="state_count",side=side,state=k,detail=r[side+"_counts"][k])
    for x in r["input_records"]:yield dict(kind="input",**x)
    for x in r["coefficients"]:
        f=x["full"] or {}
        yield dict(kind="coefficient",degree=x["degree"],required_terms=x["required_terms"],observed_terms=x["observed_terms"],missing_terms=x["missing_terms"],known_sum=x["known_sum"],complete=x["complete"],full_exact=f.get("exact"),display=f.get("display"),residual=f.get("display_minus_exact"))
def export(obj):
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\r\n");w.writerow(FIELDS)
    for row in rows(obj):
        cells=[dump(row.get(k)) for k in FIELDS]
        if any(len(x)>4096 for x in cells):raise ValueError("cell bound")
        w.writerow(cells)
    return s.getvalue()
def read_rows(text):
    if not isinstance(text,str) or len(text)>14_000_000:raise ValueError("CSV size")
    r=csv.reader(io.StringIO(text,newline=""),strict=True)
    if tuple(next(r,[]))!=FIELDS:raise ValueError("columns")
    out=[]
    for row in r:
        if len(row)!=len(FIELDS) or len(out)>=148 or any(len(x)>4096 for x in row):raise ValueError("shape")
        def bad(_):raise ValueError("nonfinite")
        v=[json.loads(x,parse_constant=bad) for x in row]
        if [dump(x) for x in v]!=row:raise ValueError("noncanonical JSON")
        out.append(dict(zip(FIELDS,v)))
    if not 24<=len(out)<=148:raise ValueError("row count")
    return out
def main():
    try:sys.stdout.buffer.write(export(load(sys.stdin.read(65537))).encode())
    except (ValueError,UnicodeError,TypeError,RecursionError,csv.Error) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
