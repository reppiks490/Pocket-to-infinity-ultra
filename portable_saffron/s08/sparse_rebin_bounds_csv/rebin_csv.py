"""Canonical inert typed CSV for sparse marginal abstract rebin bounds."""
import csv,io,json,sys
from rebin_bounds import load
from sparse_rebin import sparse,STATES
FIELDS=("kind","id","index","detail","start","end","mass","present","raw","state","possible_targets","forced_sources","possible_sources","unknown_possible_sources","known_lower","known_upper","lower","upper","upper_status","exact","outward_lower","outward_upper","lower_residual","upper_residual","certified_nearest")
META=("source_edges","target_edges","total_mass","known_total_mass","total_mass_status","all_exact","places","mode","scope")
MAX_ROWS=len(META)+len(STATES)+64
def dump(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False)
def rows(d):
    r=sparse(d)
    for k in META:yield dict(kind="summary",id=k,detail=r[k])
    for k in STATES:yield dict(kind="state",state=k,detail=r["counts"][k])
    for x in r["source_bins"]:yield dict(kind="source",**x)
    for x in r["target_bins"]:
        v=x["display"];yield dict(kind="target",**x,outward_lower=v["outward_lower"],outward_upper=v["outward_upper"],lower_residual=v["lower_display_minus_exact"],upper_residual=v["upper_display_minus_exact"],certified_nearest=v["certified_nearest"])
def export(d):
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\r\n");w.writerow(FIELDS)
    for r in rows(d):
        v=[dump(r.get(k)) for k in FIELDS]
        if any(len(x)>4096 for x in v):raise ValueError("cell bound")
        w.writerow(v)
    return s.getvalue()
def read_rows(s):
    if not isinstance(s,str) or len(s)>10_000_000:raise ValueError("CSV size")
    r=csv.reader(io.StringIO(s,newline=""),strict=True)
    if tuple(next(r,[]))!=FIELDS:raise ValueError("columns")
    out=[]
    for row in r:
        if len(row)!=len(FIELDS) or len(out)>=MAX_ROWS or any(len(x)>4096 for x in row):raise ValueError("shape")
        def bad(_):raise ValueError("nonfinite")
        v=[json.loads(x,parse_constant=bad) for x in row]
        if [dump(x) for x in v]!=row:raise ValueError("noncanonical JSON")
        out.append(dict(zip(FIELDS,v)))
    if not 16<=len(out)<=MAX_ROWS:raise ValueError("row count")
    return out
def main():
    try:sys.stdout.buffer.write(export(load(sys.stdin.read(65537))).encode())
    except (ValueError,TypeError,UnicodeError,RecursionError,csv.Error) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
