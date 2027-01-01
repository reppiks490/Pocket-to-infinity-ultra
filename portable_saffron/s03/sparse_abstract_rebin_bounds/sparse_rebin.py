"""Sparse nonnegative abstract rebin bounds; missing mass unbounded above."""
import json,sys
from fractions import Fraction as F
from rebin_bounds import edges,parse,load,calculate
from rebin_display import project,settings
STATES=("absent","null","blank","invalid","observed")
def sparse(d):
    if not isinstance(d,dict) or set(d)!={"source_edges","target_edges","mass","places","mode"}:raise ValueError("schema")
    a,b=edges(d["source_edges"]),edges(d["target_edges"]);p,m=d["places"],d["mode"];settings(p,m)
    raw=d["mass"]
    if not isinstance(raw,list) or len(raw)!=len(a)-1:raise ValueError("source mass record per bin")
    records=[];values=[];counts=dict.fromkeys(STATES,0)
    for i,r in enumerate(raw):
        if not isinstance(r,dict) or set(r)-{"value"}:raise ValueError("record schema")
        v=r.get("value");n=None
        if "value" not in r:s="absent"
        elif v is None:s="null"
        elif isinstance(v,str) and not v.strip():s="blank"
        else:
            try:
                n=parse(v)
                if n<0:raise ValueError("negative")
                s="observed"
            except ValueError:n=None;s="invalid"
        counts[s]+=1;values.append(n);records.append(dict(index=i,present="value" in r,raw=v,state=s,mass=str(n) if n is not None else None))
    # Projection of explicitly observed masses only; missing contributions are NOT estimates.
    r=calculate(a,b,[v if v is not None else F(0) for v in values]);known=r["total_mass"];r["total_mass"]=known if all(v is not None for v in values) else None
    for i,x in enumerate(r["source_bins"]):x.update(records[i])
    for x in r["target_bins"]:
        unknown=[i for i in x["possible_sources"] if values[i] is None]
        x["known_lower"]=x["lower"];x["known_upper"]=x["upper"];x["unknown_possible_sources"]=unknown
        if unknown:x["upper"]=None;x["exact"]=None
        x["upper_status"]="unbounded" if unknown else "finite"
    r["all_exact"]=all(x["exact"] is not None for x in r["target_bins"])
    r.update(input_records=records,counts=counts,known_total_mass=known,total_mass_status="finite" if r["total_mass"] is not None else "unbounded_above",scope="Marginal half-open abstract nonnegative mass bounds; lower is attainable with unknown mass zero, not imputed actual mass. Any possible unknown source makes upper unbounded; known-only bounds separate. Individual extrema not necessarily joint.")
    return project(r,p,m)
def main():
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
