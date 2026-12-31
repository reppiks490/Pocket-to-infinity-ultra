"""Synthetic quantity × declared unit-price identity, exact fixed-point integers."""
import json,re,sys
MAX_BYTES=262144
LABEL=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}")
QTY=re.compile(r"-?(?:0|[1-9][0-9]{0,8})(?:\.[0-9]{1,6})?")
AMOUNT=re.compile(r"-?(?:0|[1-9][0-9]{0,17})(?:\.[0-9]{1,6})?")
def invalid(_=None):raise ValueError()
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:invalid()
        d[k]=v
    return d
def key(v):
    if type(v) is not list or not 1<=len(v)<=8:invalid()
    out=[]
    for x in v:
        if x is None:out.append(("null",None))
        elif type(x) is bool:out.append(("bool",x))
        elif type(x) is int and abs(x)<=10**12:out.append(("int",x))
        elif type(x) is str and len(x)<=256:out.append(("str",x))
        else:invalid()
    return tuple(out)
def label(x):
    if type(x) is not str or not LABEL.fullmatch(x):invalid()
    return x
def micro(s,pattern):
    if type(s) is not str or not pattern.fullmatch(s):invalid()
    sign=-1 if s.startswith("-") else 1
    whole,_,frac=s.lstrip("-").partition(".")
    return sign*(int(whole)*1000000+int(frac.ljust(6,"0")))
def fmt(n,scale):
    whole,part=divmod(abs(n),10**scale)
    return ("-" if n<0 else "")+str(whole)+(f".{part:0{scale}d}" if scale else "")
def rounded(n,d,mode):
    q,r=divmod(abs(n),d)
    if 2*r>d or (2*r==d and (mode=="half_up" or q%2)):q+=1
    return -q if n<0 else q
def audit(req):
    if type(req) is not dict or set(req)!={"rows","rounding","amount_scale","value_unit"}:invalid()
    rows,mode,scale=req["rows"],req["rounding"],req["amount_scale"];value_unit=label(req["value_unit"])
    if type(rows) is not list or not 1<=len(rows)<=512 or type(mode) is not str or mode not in ("half_even","half_up") or type(scale) is not int or not 0<=scale<=6:invalid()
    amount_factor=10**(6-scale);product_factor=10**(12-scale)
    groups={};items={};out=[];arity=None
    for i,r in enumerate(rows):
        if type(r) is not dict or set(r)!={"key","unit","quantity","unit_price","amount"}:invalid()
        k=key(r["key"]);u=label(r["unit"])
        if arity is None:arity=len(k)
        if len(k)!=arity:invalid()
        q=micro(r["quantity"],QTY);p=micro(r["unit_price"],QTY);a=micro(r["amount"],AMOUNT)
        if p<0 or a%amount_factor:invalid()
        a//=amount_factor;product=q*p;expected=rounded(product,product_factor,mode)
        mismatch=a!=expected
        out.append({"index":i,"key":r["key"],"unit":u,"quantity":fmt(q,6),"unit_price":fmt(p,6),"declared_amount":fmt(a,scale),"expected_amount":fmt(expected,scale),"amount_delta":fmt(a-expected,scale),"zero_quantity":q==0,"status":"mismatch" if mismatch else "match"})
        item=items.setdefault(k,{"key":r["key"],"units":[]})
        if u not in item["units"]:item["units"].append(u)
        g=groups.setdefault((k,u),{"key":r["key"],"unit":u,"indices":[],"quantity":0,"declared":0,"expected":0,"product":0,"mismatches":[]})
        g["indices"].append(i);g["quantity"]+=q;g["declared"]+=a;g["expected"]+=expected;g["product"]+=product
        if mismatch:g["mismatches"].append(i)
    mixed=[{**v,"quantity_total":None} for v in items.values() if len(v["units"])>1]
    gs=[]
    for g in groups.values():
        aggregate=rounded(g["product"],product_factor,mode)
        gs.append({"key":g["key"],"unit":g["unit"],"source_indices":g["indices"],"quantity_total":fmt(g["quantity"],6),"declared_amount_total":fmt(g["declared"],scale),"expected_amount_total":fmt(g["expected"],scale),"amount_delta":fmt(g["declared"]-g["expected"],scale),"rounded_aggregate_product":fmt(aggregate,scale),"rounding_scope_delta":fmt(aggregate-g["expected"],scale),"mismatch_indices":g["mismatches"]})
    return {"status":"review_required" if mixed or any(x["status"]=="mismatch" for x in out) else "pass","value_unit":value_unit,"policy":{"amount_scale":scale,"rounding":mode,"round_at":"per_row"},"rows":out,"groups":gs,"mixed_unit_items":mixed}
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:invalid()
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=invalid)
        print(json.dumps(audit(req),ensure_ascii=True,separators=(",",":")));return 0
    except (ValueError,TypeError,UnicodeError,RecursionError):print('{"error":"invalid_request"}');return 2
if __name__=="__main__":sys.exit(main())
