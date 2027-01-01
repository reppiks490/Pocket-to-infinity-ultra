"""Canonical inert JSON-cell CSV for sparse abstract interval rank bounds."""
import csv,io,json,sys
from sparse_rank import sparse
from rank_bounds import load
FIELDS=("kind","id","detail","present","raw","state","low","high","rank_min","rank_max","certain_lower","possible_lower","possible_ties","certain_ties","fraction_min","fraction_max","outward_min","outward_max","certified","full_available")
META=("declared_count","observed_count","unavailable_count","complete","places","mode","scope")
STATES=("absent","null","blank","invalid","observed")
def dump(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False)
def rows(obj):
    s=sparse(obj)
    for k in META:yield dict(kind="summary",id=k,detail=s[k])
    for k in STATES:yield dict(kind="summary",id="state_"+k,detail=s["counts"][k])
    for row in s["rows"]:
        v=row["observed_subset"] or {};f=v.get("strict_lower_fraction") or {}
        yield dict(kind="record",id=row["id"],present=row["present"],raw=row["raw"],state=row["state"],low=v.get("low"),high=v.get("high"),rank_min=v.get("rank_min"),rank_max=v.get("rank_max"),certain_lower=v.get("certain_strictly_lower"),possible_lower=v.get("possible_strictly_lower"),possible_ties=v.get("possible_ties"),certain_ties=v.get("certain_ties"),fraction_min=f.get("minimum"),fraction_max=f.get("maximum"),outward_min=f.get("outward_minimum"),outward_max=f.get("outward_maximum"),certified=f.get("certified_nearest"),full_available=row["full_declared"] is not None)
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
        if len(row)!=len(FIELDS) or len(out)>=76 or any(len(x)>4096 for x in row):raise ValueError("shape")
        def bad(_):raise ValueError("nonfinite")
        v=[json.loads(x,parse_constant=bad) for x in row]
        if [dump(x) for x in v]!=row:raise ValueError("noncanonical input")
        out.append(dict(zip(FIELDS,v)))
    if not 13<=len(out)<=76:raise ValueError("row count")
    return out
def main():
    try:sys.stdout.buffer.write(export(load(sys.stdin.read(65537))).encode())
    except (ValueError,UnicodeError,RecursionError,csv.Error) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
