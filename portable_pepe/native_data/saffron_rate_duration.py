"""Exact piecewise ordinary rate and duration reconciliation."""
from fractions import Fraction
import hashlib,json,re,sys
LIMIT=65536
NUM=re.compile(r"[+-]?[0-9]{1,18}(?:\.[0-9]{1,12})?\Z")
RATES={"m/s":("m",Fraction(1)),"cm/s":("m",Fraction(1,100)),"km/h":("m",Fraction(5,18)),
       "L/min":("L",Fraction(1,60)),"mL/s":("L",Fraction(1,1000)),
       "items/s":("item",Fraction(1)),"items/min":("item",Fraction(1,60)),"items/h":("item",Fraction(1,3600))}
TIME={"s":1,"min":60,"h":3600}
def parse(v):
    if type(v) is not str or not NUM.fullmatch(v):raise ValueError("expected bounded decimal string")
    return Fraction(v)
def unique(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("duplicate JSON field")
        d[k]=v
    return d
def evaluate(raw):
    if len(raw)>LIMIT:raise ValueError("input exceeds 65536 bytes")
    a=json.loads(raw.decode("utf8"),object_pairs_hook=unique)
    if type(a) is not dict or set(a)!={"segments"}:raise ValueError("invalid envelope")
    rows=a["segments"]
    if type(rows) is not list or not 1<=len(rows)<=64:raise ValueError("expected one to 64 segments")
    unit=None;total=duration=Fraction();detail=[]
    for row in rows:
        if type(row) is not dict or set(row)!={"rate","rate_unit","duration","duration_unit"}:raise ValueError("invalid segment")
        rate=parse(row["rate"]);d=parse(row["duration"]);ru,du=row["rate_unit"],row["duration_unit"]
        if type(ru) is not str or type(du) is not str or ru not in RATES or du not in TIME:raise ValueError("unsupported unit")
        if d<=0:raise ValueError("duration must be positive")
        u,factor=RATES[ru]
        if unit is not None and u!=unit:raise ValueError("mixed dimensions")
        unit=u;seconds=d*TIME[du];canonical=rate*factor;q=canonical*seconds
        detail.append({"quantity_unit":u,"seconds":str(seconds),"rate_per_second":str(canonical),"net_quantity":str(q)})
        duration+=seconds;total+=q
    return {"schema":"saffron-exact-rate-duration-v1","input_sha256":hashlib.sha256(raw).hexdigest(),"quantity_unit":unit,
            "total_seconds":str(duration),"total_quantity":str(total),"mean_rate_per_second":str(total/duration),"segments":detail,
            "convention":"signed piecewise constant rates over successive positive durations; net quantity, not overlapping intervals or physical travel distance"}
def main():
    try:r=evaluate(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,RecursionError) as e:
        print(json.dumps({"error":str(e)}));return 2
    print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
