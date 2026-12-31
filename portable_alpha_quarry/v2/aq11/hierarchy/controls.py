"""Bounded offline typed-group control total reconciliation."""
import json,re,sys
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
MAX_BYTES=262144
MAX_ROWS=512
AMOUNT=re.compile(r"-?(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,8})?")
CONTROL=re.compile(r"-?(?:0|[1-9][0-9]{0,14})(?:\.[0-9]{1,8})?")
ROUND={"half_even":ROUND_HALF_EVEN,"half_up":ROUND_HALF_UP}
def fail():
    raise ValueError("invalid_request")
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:fail()
        d[k]=v
    return d
def typed_key(key):
    if type(key) is not list or not 1<=len(key)<=8:fail()
    out=[]
    for v in key:
        t=type(v)
        if v is None:out.append(("null",None))
        elif t is bool:out.append(("bool",v))
        elif t is int and abs(v)<=10**12:out.append(("int",v))
        elif t is str and len(v)<=256:out.append(("str",v))
        else:fail()
    return tuple(out)
def amount(s,kind):
    if type(s) is not str or not (CONTROL if kind=="control" else AMOUNT).fullmatch(s):fail()
    return Decimal(s)
def reconcile(req):
    if type(req) is not dict or set(req)!={"source","controls","scale","rounding","round_at"}:fail()
    scale,rounding,at=req["scale"],req["rounding"],req["round_at"]
    if type(scale) is not int or not 0<=scale<=6 or type(rounding) is not str or rounding not in ROUND or type(at) is not str or at not in ("aggregate","per_row"):fail()
    src,ctrl=req["source"],req["controls"]
    if type(src) is not list or type(ctrl) is not list or len(src)>MAX_ROWS or len(ctrl)>MAX_ROWS or not (src or ctrl):fail()
    groups={};arity=None
    with localcontext() as ctx:
        ctx.prec=40
        quantum=Decimal(1).scaleb(-scale)
        def q(x):return x.quantize(quantum,rounding=ROUND[rounding])
        def fmt(x):return format(x.copy_abs() if x==0 else x,"."+str(scale)+"f")
        for kind,rows,field in (("source",src,"amount"),("control",ctrl,"total")):
            for idx,row in enumerate(rows):
                if type(row) is not dict or set(row)!={"key",field}:fail()
                key=typed_key(row["key"])
                if arity is None:arity=len(key)
                if len(key)!=arity:fail()
                value=amount(row[field],kind)
                if kind=="control" and value!=q(value):fail()
                g=groups.setdefault(key,{"key":row["key"],"source":[],"control":[]})
                g[kind].append((idx,value))
        out=[]
        for g in groups.values():
            ss,cc=g["source"],g["control"]
            raw=sum((v for _,v in ss),Decimal(0))
            actual=q(raw) if at=="aggregate" else sum((q(v) for _,v in ss),Decimal(0))
            problems=[]
            if not ss:problems.append("missing_source")
            if not cc:problems.append("missing_control")
            if len(cc)>1:problems.append("duplicate_control")
            delta=None
            if ss and len(cc)==1:
                delta=actual-cc[0][1]
                if delta!=0:problems.append("total_mismatch")
            out.append({"key":g["key"],"status":"fail" if problems else "pass","issues":problems,
                        "source_indices":[idx for idx,_ in ss],"controls":[{"index":idx,"total":fmt(v)} for idx,v in cc],
                        "source_count":len(ss),"actual":fmt(actual) if ss else None,"delta":fmt(delta) if delta is not None else None})
        failures=sum(x["status"]=="fail" for x in out)
        return {"status":"fail" if failures else "pass","groups":out,"failed_groups":failures,"source_rows":len(src),"control_rows":len(ctrl),"policy":{"scale":scale,"rounding":rounding,"round_at":at}}
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:fail()
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:fail())
        print(json.dumps(reconcile(req),ensure_ascii=True,separators=(",",":")))
        return 0
    except (ValueError,TypeError,RecursionError,UnicodeError):
        print('{"error":"invalid_request"}')
        return 2
if __name__=="__main__":sys.exit(main())
