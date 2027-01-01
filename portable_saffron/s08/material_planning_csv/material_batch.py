"""Plan only items with explicit valid same-unit stock. No matching or purchasing."""
import json,math,re,sys
from fractions import Fraction
from pack_plan import plan,quantity,parse
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z")
def require(ok,msg):
    if not ok:raise ValueError(msg)
def label(v):
    return type(v) is str and ID.fullmatch(v) is not None
def audit(req):
    require(type(req) is dict and set(req)=={"batches","items","stock"},"batch schema")
    n,items,stock=req["batches"],req["items"],req["stock"]
    require(type(n) is int and 0<=n<=100000,"batch count")
    require(type(items) is list and len(items)<=500 and type(stock) is list and len(stock)<=500,"item limit")
    declared={};observed={}
    for i in items:
        require(type(i) is dict and set(i)=={"id","unit","per_batch","pack_size"},"item schema")
        k=i["id"];require(label(k) and k not in declared and label(i["unit"]),"item identity/unit")
        quantity(i["per_batch"]);require(quantity(i["pack_size"])>0,"positive pack size")
        declared[k]=i
    for s in stock:
        require(type(s) is dict and {"id","unit"}<=set(s)<={"id","unit","available"},"stock schema")
        k=s["id"];require(label(k) and k in declared and k not in observed and label(s["unit"]),"stock identity/unit")
        if "available" in s:
            v=s["available"];require(v is None or type(v) in (str,int,bool,float),"stock scalar")
            if type(v) is str:require(len(v)<=128,"stock text limit")
            if type(v) is float:require(math.isfinite(v),"nonfinite stock scalar")
        observed[k]=s
    out=[];planned=0;packs=0
    for k,i in sorted(declared.items()):
        r={"id":k,"unit":i["unit"],"per_batch":i["per_batch"],"pack_size":i["pack_size"],"required":str(quantity(i["per_batch"])*n),"plan":None}
        if k not in observed:status="absent_stock"
        else:
            s=observed[k];r["stock"]=s
            if s["unit"]!=i["unit"]:status="unit_mismatch"
            elif "available" not in s:status="missing_quantity"
            elif s["available"] is None:status="null_quantity"
            elif type(s["available"]) is str and not s["available"].strip():status="blank_quantity"
            else:
                try:quantity(s["available"])
                except ValueError:status="invalid_quantity"
                else:
                    calc=plan({"per_batch":i["per_batch"],"pack_size":i["pack_size"],"available":s["available"],"batches":n})
                    status="planned";r["plan"]=calc;planned+=1;packs+=calc["packs"]
        r["status"]=status;out.append(r)
    count=len(out)
    return {"batches":n,"summary":{"items":count,"planned":planned,"coverage":str(Fraction(planned,count)) if count else None,"unplanned":count-planned,"known_packs":packs,"all_items_planned":count>0 and planned==count},"items":out}
if __name__=="__main__":
    try:print(json.dumps(audit(parse(sys.stdin.read(500001))),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)
