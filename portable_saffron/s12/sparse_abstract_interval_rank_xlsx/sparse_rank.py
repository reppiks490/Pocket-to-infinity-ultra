"""Explicit coverage for independent abstract interval rank bounds."""
import json,sys
from rank_bounds import ID,interval,load
from rank_display import display
def sparse(data):
    if not isinstance(data,dict) or set(data)!={"declared","items","places","mode"}:raise ValueError("declared,items,places,mode required")
    ids,v,p,m=data["declared"],data["items"],data["places"],data["mode"]
    if not isinstance(ids,list) or not 1<=len(ids)<=64 or any(not isinstance(k,str) or not ID.fullmatch(k) for k in ids) or len(set(ids))!=len(ids):raise ValueError("1–64 unique declared abstract IDs")
    if not isinstance(v,dict) or set(v)-set(ids):raise ValueError("undeclared record")
    if type(p)is not int or not 0<=p<=32 or m not in ("half_even","half_up"):raise ValueError("invalid display")
    counts={s:0 for s in ("absent","null","blank","invalid","observed")}
    rows=[];valid={}
    for k in sorted(ids):
        x=v.get(k)
        if k not in v:s="absent"
        elif x is None:s="null"
        elif isinstance(x,str) and not x.strip():s="blank"
        else:
            try:interval(x);valid[k]=x;s="observed"
            except ValueError:s="invalid"
        counts[s]+=1
        rows.append({"id":k,"present":k in v,"raw":x,"state":s})
    known=display({"items":valid,"places":p,"mode":m}) if valid else None
    complete=len(valid)==len(ids)
    for row in rows:
        row["observed_subset"]=known["items"].get(row["id"]) if known else None
        row["full_declared"]=row["observed_subset"] if complete else None
    return {"declared_count":len(ids),"observed_count":len(valid),"unavailable_count":len(ids)-len(valid),"complete":complete,"counts":counts,"places":p,"mode":m,"scope":"observed-subset marginal competition rank only; full declared rank unavailable if any interval is missing or invalid","rows":rows}
def main():
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
