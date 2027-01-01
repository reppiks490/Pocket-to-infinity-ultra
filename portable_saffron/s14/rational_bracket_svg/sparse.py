"""Explicit sparse rational approximation and tolerance coverage."""
import json,sys,re
from fractions import Fraction
import approx,tolerance

def evaluate(obj):
    if not isinstance(obj,dict) or set(obj)!={"items","max_denominator","tolerance"}:raise ValueError("invalid batch schema")
    m=obj["max_denominator"];t=obj["tolerance"]; items=obj["items"]
    tolerance.evaluate({"value":"0","tolerance":t,"max_denominator":m})
    if not isinstance(items,list) or not 1<=len(items)<=64:raise ValueError("items must contain 1..64 records")
    counts={k:0 for k in ("absent","null","blank","invalid","observed")}
    seen=set();rs=[];feasible=0
    for item in items:
        if not isinstance(item,dict) or not "id" in item or set(item)-{"id","value"}:raise ValueError("invalid record")
        k=item["id"]
        if not isinstance(k,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}",k) or k in seen:raise ValueError("invalid/duplicate ID")
        seen.add(k); original=item.get("value");a=b=None
        if "value" not in item:state="absent"
        elif original is None:state="null"
        elif isinstance(original,str) and not original.strip():state="blank"
        else:
            try:
                a=approx.evaluate({"value":original,"max_denominator":m})
                b=tolerance.evaluate({"value":original,"tolerance":t,"max_denominator":m})
                state="observed";feasible+=b["status"]=="feasible"
            except ValueError:state="invalid";a=b=None
        counts[state]+=1
        row={"id":k,"state":state,"approx":a,"tolerance":b}
        if "value" in item:row["raw"]=original
        rs.append(row)
    o=counts["observed"]
    return {"declared":len(items),"observed":o,"coverage":str(Fraction(o,len(items))),"counts":counts,
            "max_denominator":m,"declared_tolerance":str(tolerance.literal(t)),"feasible":feasible,
            "infeasible":o-feasible,"observed_fraction_feasible":str(Fraction(feasible,o)) if o else None,"items":rs}
if __name__=="__main__":
    try:
        b=sys.stdin.buffer.read(65537)
        if len(b)>65536:raise ValueError("input exceeds 64 KiB")
        print(json.dumps(evaluate(json.loads(b)),sort_keys=True,ensure_ascii=True))
    except (ValueError,UnicodeError,RecursionError) as e:
        print("invalid input:",e,file=sys.stderr);sys.exit(2)
