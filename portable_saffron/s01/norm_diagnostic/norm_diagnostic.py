"""Bounded numerical norm diagnostics against exact squared rational values."""
from fractions import Fraction
import hashlib,json,math,re,sys
LIMIT=32768
NUM=re.compile(r"[+-]?[0-9]{1,18}(?:\.[0-9]{1,12})?(?:[eE]([+-]?[0-9]{1,3}))?\Z")
def parse(s):
    m=NUM.fullmatch(s) if type(s) is str else None
    if not m or (m[1] is not None and abs(int(m[1]))>300):raise ValueError("expected bounded decimal scientific string")
    return Fraction(s)
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate JSON field")
        d[k]=v
    return d
def evaluate(raw):
    if len(raw)>LIMIT:raise ValueError("input exceeds 32768 bytes")
    a=json.loads(raw.decode("utf8"),object_pairs_hook=unique)
    if type(a) is not dict or set(a)!={"values","relative_squared_tolerance"}:raise ValueError("invalid envelope")
    if type(a["values"]) is not list or not 1<=len(a["values"])<=32:raise ValueError("expected 1–32 values")
    exact=[parse(x) for x in a["values"]];tol=parse(a["relative_squared_tolerance"])
    if tol<0:raise ValueError("negative tolerance")
    binary=[float(x) for x in exact]
    if any(not math.isfinite(x) for x in binary):raise ValueError("nonfinite input float")
    reference=sum((x*x for x in exact),Fraction())
    def measure(x):
        if not math.isfinite(x):return {"value":None,"relative_squared_error":None,"within_tolerance":False,"status":"nonfinite result"}
        sq=Fraction.from_float(x)**2
        if reference==0:
            rel=Fraction() if sq==0 else None
        else:rel=abs(sq-reference)/reference
        return {"value":x,"relative_squared_error":str(rel) if rel is not None else None,
                "within_tolerance":rel is not None and rel<=tol,"status":"finite result"}
    naive=math.sqrt(sum(x*x for x in binary));stable=math.hypot(*binary)
    return {"schema":"saffron-norm-diagnostic-v1","input_sha256":hashlib.sha256(raw).hexdigest(),
            "exact_squared_norm":str(reference),"relative_squared_tolerance":str(tol),
            "naive":measure(naive),"stable":measure(stable)}
def main():
    try:r=evaluate(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,RecursionError,OverflowError) as e:
        print(json.dumps({"error":str(e)}));return 2
    print(json.dumps(r,indent=2,sort_keys=True,allow_nan=False));return 0
if __name__=="__main__":raise SystemExit(main())
