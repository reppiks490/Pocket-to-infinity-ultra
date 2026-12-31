"""Exact bounded rational-to-integer adapter for the pinned weighted influence core."""
from fractions import Fraction
from pathlib import Path
import hashlib,json,math,re,subprocess,sys
LIMIT=65536
CAP=999999999999999999
TOKEN=re.compile(r"[+-]?[0-9]{1,18}(?:/[0-9]{1,18}|\.[0-9]{1,12})?\Z")
CORE_SHA="b7f9c193a74eb99290777cb8b8fe5030c0b9d8e784fb8869b4e7ba6352adeea4"
def unique(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("duplicate JSON field")
        d[k]=v
    return d
def parse(x):
    if type(x) is not str or not TOKEN.fullmatch(x):raise ValueError("expected bounded decimal or numerator/denominator string")
    return Fraction(x)
def scale_for(xs):
    s=1
    for x in xs:
        s=math.lcm(s,x.denominator)
        if s>CAP:raise ValueError("common denominator exceeds 18 digits")
    return s
def integer(x,s):
    n=x*s
    if n.denominator!=1 or abs(n)>CAP:raise ValueError("scaled integer exceeds 18 digits")
    return str(n.numerator)
def evaluate(raw):
    if len(raw)>LIMIT:raise ValueError("input exceeds 65536 bytes")
    a=json.loads(raw.decode("utf8"),object_pairs_hook=unique)
    if type(a) is not dict or set(a)!={"observations"}:raise ValueError("expected observations envelope")
    rows=a["observations"]
    if type(rows) is not list or not 1<=len(rows)<=64:raise ValueError("expected 1–64 observations")
    vals=[];weights=[];seen=set()
    for r in rows:
        if type(r) is not dict or set(r)!={"id","value","weight"}:raise ValueError("invalid row")
        name=r["id"]
        if type(name) is not str or not 1<=len(name)<=128 or name in seen:raise ValueError("duplicate or invalid ID")
        seen.add(name)
        v,w=parse(r["value"]),parse(r["weight"])
        if w<0:raise ValueError("negative weight")
        vals.append(v);weights.append(w)
    vs,ws=scale_for(vals),scale_for(weights)
    converted={"observations":[{"id":r["id"],"value":integer(v,vs),"weight":integer(w,ws)} for r,v,w in zip(rows,vals,weights)]}
    transformed=json.dumps(converted,ensure_ascii=True,separators=(",",":")).encode()
    # Fixed, exact project-owned sibling; never dispatch a caller-chosen program.
    core=Path(__file__).resolve().with_name("saffron_weighted_influence.py")
    if not core.is_file() or hashlib.sha256(core.read_bytes()).hexdigest()!=CORE_SHA:raise ValueError("missing or mismatched pinned influence core")
    p=subprocess.run([sys.executable,"-B",str(core)],input=transformed,capture_output=True,timeout=10)
    r=json.loads(p.stdout.decode("utf8"))
    if p.returncode!=0:raise ValueError(r.get("error","core refused"))
    if r["input_sha256"]!=hashlib.sha256(transformed).hexdigest():raise ValueError("core input receipt mismatch")
    def unscale(x,s):return None if x is None else str(Fraction(x)/s)
    r["weighted_mean"]=unscale(r["weighted_mean"],vs)
    r["total_weight"]=unscale(r["total_weight"],ws)
    for row in r["observations"]:
        row["leave_one_out_mean"]=unscale(row["leave_one_out_mean"],vs)
        row["delta"]=unscale(row["delta"],vs)
    r["core_input_sha256"]=r.pop("input_sha256")
    r.update(schema="saffron-rational-influence-adapter-v1",input_sha256=hashlib.sha256(raw).hexdigest(),
             core_sha256=CORE_SHA,value_scale=str(vs),weight_scale=str(ws),
             convention="explicit common integer scaling; descriptive exact rational influence only")
    return r
def main():
    try:r=evaluate(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,RecursionError,ZeroDivisionError,subprocess.TimeoutExpired,OSError) as e:
        print(json.dumps({"error":str(e)},ensure_ascii=True));return 2
    print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
