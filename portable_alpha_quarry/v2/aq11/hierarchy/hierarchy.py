"""Two-level exact control total audit, pinned original AQ11 arithmetic."""
import hashlib,json,pathlib,sys
from decimal import Decimal,localcontext
PIN_SHA="3d4a65edae0bdc101afd6fc392d5036c41e6010a9dd99d9f66675f2e2233d9ad"
MAX_BYTES=262144
class DependencyError(Exception): pass
def load_pin():
    try: raw=PIN.encode() if "PIN" in globals() else pathlib.Path(__file__).with_name("controls.py").read_bytes()
    except OSError: raise DependencyError()
    if hashlib.sha256(raw).hexdigest()!=PIN_SHA: raise DependencyError()
    scope={"__name__":"aq11_pinned"}
    exec(compile(raw,"controls.py","exec"),scope)
    return scope
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError()
        d[k]=v
    return d
def reject(_):raise ValueError()
def audit(req):
    if type(req) is not dict or set(req)!={"source","child_controls","parent_controls","parent_length","child_length","scale","rounding","round_at"}:raise ValueError()
    p,c=req["parent_length"],req["child_length"]
    if type(p) is not int or type(c) is not int or not 1<=p<c<=8:raise ValueError()
    pin=load_pin(); typed=pin["typed_key"]; reconcile=pin["reconcile"]
    source,child,parent=req["source"],req["child_controls"],req["parent_controls"]
    for rows,length,field in ((source,c,"amount"),(child,c,"total"),(parent,p,"total")):
        if type(rows) is not list or len(rows)>512:raise ValueError()
        for row in rows:
            if type(row) is not dict or set(row)!={"key",field} or len(typed(row["key"]))!=length:raise ValueError()
    if not (source or child or parent):raise ValueError()
    policy={k:req[k] for k in ("scale","rounding","round_at")}
    # Empty level is representable, while the other validates policy and data.
    def run(src,ctrl):
        if not (src or ctrl):
            return {"status":"pass","groups":[],"failed_groups":0,"source_rows":0,"control_rows":0,"policy":policy}
        return reconcile({"source":src,"controls":ctrl,**policy})
    pc=run([{"key":r["key"][:p],"amount":r["amount"]} for r in source],parent)
    cc=run(source,child)
    pm={typed(g["key"]):g for g in pc["groups"]}
    prefix={typed(g["key"]):g["key"] for g in pc["groups"]}
    cm={}
    for g in cc["groups"]:
        key=typed(g["key"][:p]);prefix.setdefault(key,g["key"][:p]);cm.setdefault(key,[]).append(g)
    out=[]
    with localcontext() as ctx:
        ctx.prec=40
        def fmt(n):return format(n.copy_abs() if n==0 else n,"."+str(req["scale"])+"f")
        for key,rawkey in prefix.items():
            pg=pm.get(key);cg=cm.get(key,[])
            # Display a sum only if every child has exactly one declaration.
            declared=all(len(g["controls"])==1 for g in cg) and bool(cg)
            total=sum((Decimal(g["controls"][0]["total"]) for g in cg),Decimal(0)) if declared else None
            act=Decimal(pg["actual"]) if pg and pg["actual"] is not None else None
            delta=act-total if act is not None and total is not None else None
            issues=[]
            if pg is None:issues.append("missing_parent_group")
            elif pg["status"]!="pass":issues.append("parent_control_exception")
            if not cg:issues.append("missing_child_groups")
            if any(g["status"]!="pass" for g in cg):issues.append("child_control_exception")
            if issues:status="unresolved_control_exception"
            elif delta==0:status="match"
            elif req["round_at"]=="aggregate":status="rounding_scope_drift"
            else:status="arithmetic_invariant_failure";issues.append("per_row_sum_not_conserved")
            out.append({"parent_key":rawkey,"status":status,"issues":issues,
                        "parent_source_actual":fmt(act) if act is not None else None,
                        "sum_declared_children":fmt(total) if total is not None else None,
                        "delta":fmt(delta) if delta is not None else None,
                        "child_keys":[g["key"] for g in cg]})
    bad=any(x["status"] not in ("match","rounding_scope_drift") for x in out)
    return {"status":"fail" if bad or pc["status"]=="fail" or cc["status"]=="fail" else "pass","parent":pc,"child":cc,"rollups":out}
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:raise ValueError()
        req=json.loads(raw.decode(),object_pairs_hook=unique,parse_constant=reject)
        print(json.dumps(audit(req),ensure_ascii=True,separators=(",",":")));return 0
    except DependencyError:print('{"error":"dependency_integrity"}');return 2
    except (ValueError,TypeError,RecursionError,UnicodeError):print('{"error":"invalid_request"}');return 2
if __name__=="__main__":sys.exit(main())
