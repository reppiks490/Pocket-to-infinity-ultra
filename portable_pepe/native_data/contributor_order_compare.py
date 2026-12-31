"""Compare caller-supplied abstract contributor-order claims; no identity inference."""
import re
def ident(s):
    return type(s) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,63}",s) is not None
def compare(a):
    if type(a) is not dict or set(a)!={"left","right"}:raise ValueError("two claims required")
    l,r=a["left"],a["right"]
    for c in (l,r):
        if type(c) is not dict or set(c)!={"work","source","scope","contributors"} or not ident(c["work"]) or not ident(c["source"]) or c["scope"] not in ("complete","partial","unknown"):
            raise ValueError("invalid claim metadata")
        v=c["contributors"]
        if c["scope"]=="unknown":
            if v is not None:raise ValueError("unknown scope must have null list")
        elif type(v) is not list or len(v)>128 or any(not ident(x) for x in v) or len(set(v))!=len(v):
            raise ValueError("unique bounded abstract contributors required")
    if l["work"]!=r["work"] or l["source"]==r["source"]:raise ValueError("matching work and distinct sources required")
    lv,rv=l["contributors"],r["contributors"]
    if lv is None or rv is None:
        return {"left":l,"right":r,"status":"unknown","shared":[],"left_only":None,"right_only":None,"inversions":None}
    ls,rs=set(lv),set(rv);shared=[x for x in lv if x in rs];rank={x:i for i,x in enumerate(rv)}
    inversions=sum(rank[x]>rank[y] for i,x in enumerate(shared) for y in shared[i+1:])
    left_only=[x for x in lv if x not in rs];right_only=[x for x in rv if x not in ls]
    conflict=(inversions>0 or (l["scope"]=="complete" and bool(right_only)) or (r["scope"]=="complete" and bool(left_only)))
    if conflict:status="literal_disagreement"
    elif l["scope"]==r["scope"]=="complete":status="complete_order_agreement"
    else:status="compatible_partial_claims"
    return {"left":l,"right":r,"status":status,"shared":shared,"left_only":left_only,"right_only":right_only,"inversions":inversions}
