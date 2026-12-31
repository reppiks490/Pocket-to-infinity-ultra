"""Exact signed decimal row rounding with conserved rounded aggregate."""
import hashlib,json,re,sys
from fractions import Fraction as F
MAX=65536
NUMBER=re.compile(r"-?(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,8})?")
ID=re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,47}")
def fail():raise ValueError("invalid bounded rounding worksheet")
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:fail()
        d[k]=v
    return d
def nearest(x,mode):
    if mode=="half_even":return round(x)
    return (-1 if x<0 else 1)*int(abs(x)+F(1,2))
def fixed(x,scale):
    sign="-" if x<0 else "";digits=str(abs(x)).zfill(scale+1)
    return sign+(digits[:-scale]+"."+digits[-scale:] if scale else digits)
def evaluate(raw):
    if not 0<len(raw)<=MAX:fail()
    a=json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _:fail())
    if type(a)is not dict or set(a)!={"scale","mode","rows"}:fail()
    scale,mode,rows=a["scale"],a["mode"],a["rows"]
    if type(scale)is not int or not 0<=scale<=6 or mode not in ("half_even","half_away") or type(rows)is not list or not 1<=len(rows)<=512:fail()
    seen=set();q=[];fac=10**scale
    for r in rows:
        if type(r)is not dict or set(r)!={"id","value"}:fail()
        i,v=r["id"],r["value"]
        if type(i)is not str or not ID.fullmatch(i) or i in seen or type(v)is not str or not NUMBER.fullmatch(v):fail()
        seen.add(i);q.append(F(v)*fac)
    total=sum(q);target=nearest(total,mode)
    floors=[x.__floor__() for x in q];need=target-sum(floors)
    order=sorted(range(len(q)),key=lambda i:(-(q[i]-floors[i]),i))
    if not 0<=need<=sum(x.denominator!=1 for x in q):fail()
    selected=set(order[:need]);out=[]
    for i,(r,x,lo) in enumerate(zip(rows,q,floors)):
        allocated=lo+(i in selected);indiv=nearest(x,mode)
        out.append({"id":r["id"],"input":r["value"],"allocated_units":allocated,"rounded_value":fixed(allocated,scale),"independent_units":indiv,"adjustment_units":allocated-indiv,"exact_error_units":str(allocated-x)})
    assert sum(r["allocated_units"] for r in out)==target
    return {"scale":scale,"mode":mode,"input_sha256":hashlib.sha256(raw).hexdigest(),"exact_total":str(total/fac),"rounded_total_units":target,"rounded_total":fixed(target,scale),"independent_total_units":sum(r["independent_units"] for r in out),"rows":out,"method":"floor then largest fractional remainder; input order ties; minimizes squared rounding error among floor/ceiling choices at conserved aggregate"}
def main():
    try:print(json.dumps(evaluate(sys.stdin.buffer.read(MAX+1)),sort_keys=True,indent=2))
    except (ValueError,UnicodeError,TypeError,RecursionError):print("Invalid bounded rounding worksheet",file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
