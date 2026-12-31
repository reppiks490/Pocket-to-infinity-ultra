"""Exact bounded material pack count for supplied same-unit quantities, no purchase."""
import json,re,sys
from fractions import Fraction
DEC=re.compile(r"(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,30})?\Z")
def quantity(x):
    if type(x) is not str or not DEC.fullmatch(x):raise ValueError("nonnegative decimal string required")
    return Fraction(x)
def plan(req):
    if type(req) is not dict or set(req)!={"per_batch","batches","available","pack_size"}:raise ValueError("quantity schema")
    n=req["batches"]
    if type(n) is not int or not 0<=n<=100000:raise ValueError("batch count")
    per,stock,size=(quantity(req[k]) for k in ("per_batch","available","pack_size"))
    if size<=0:raise ValueError("pack size must be positive")
    need=per*n;short=max(Fraction(0),need-stock);q=short/size;packs=(q.numerator+q.denominator-1)//q.denominator
    obtained=packs*size;remaining=stock+obtained-need
    return {"required":str(need),"available":str(stock),"pack_size":str(size),"shortfall":str(short),"packs":packs,"pack_quantity":str(obtained),"remaining":str(remaining),"rounding":"ceiling_whole_packs"}
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate key")
        d[k]=v
    return d
def parse(s):
    if len(s)>500000:raise ValueError("input limit")
    return json.loads(s,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite")))
if __name__=="__main__":
    try:print(json.dumps(plan(parse(sys.stdin.read(500001))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)
