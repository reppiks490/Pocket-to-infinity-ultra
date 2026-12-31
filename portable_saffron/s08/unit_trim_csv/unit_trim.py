"""Unit-normalized exact weighted robust worksheet, ordinary measurements only."""
from pathlib import Path
from fractions import Fraction as F
import hashlib,json,sys
PIN="b643b322ec9776f8dd20feb77873abca99253262e3501b3c2fb0e8d6932ae558"
LIMIT=65536
# Explicit affine maps into each dimension's base unit (K, m, kg).
TABLE={
    "temperature_absolute":{"K":(F(1),F(0)),"C":(F(1),F(27315,100)),"F":(F(5,9),F(45967,180))},
    "temperature_difference":{"K":(F(1),F(0)),"C":(F(1),F(0)),"F":(F(5,9),F(0))},
    "length":{"m":(F(1),F(0)),"cm":(F(1,100),F(0)),"mm":(F(1,1000),F(0)),"km":(F(1000),F(0)),"in":(F(127,5000),F(0))},
    "mass":{"kg":(F(1),F(0)),"g":(F(1,1000),F(0)),"mg":(F(1,1000000),F(0))}
}
def sha(b):return hashlib.sha256(b).hexdigest()
def evaluate(raw):
    if type(raw) is not bytes or len(raw)>LIMIT:raise ValueError("invalid or oversized input")
    f=Path(__file__).resolve().with_name("weighted_trim.py")
    if sha(f.read_bytes())!=PIN:raise ValueError("pinned weighted trim dependency mismatch")
    from weighted_trim import evaluate as trim_eval,number,unique
    d=json.loads(raw.decode("utf8"),object_pairs_hook=unique)
    if type(d) is not dict or set(d)!={"dimension","output_unit","trim_each_tail","observations"}:raise ValueError("unexpected input fields")
    dim,target=d["dimension"],d["output_unit"]
    if type(dim)is not str or dim not in TABLE or type(target)is not str or target not in TABLE[dim]:raise ValueError("unsupported dimension or output unit")
    rows=d["observations"]
    if type(rows)is not list or not 1<=len(rows)<=64:raise ValueError("expected 1–64 rows")
    ta,tb=TABLE[dim][target]
    normalized=[];core=[]
    for row in rows:
        if type(row)is not dict or set(row)!={"value","unit","weight"}:raise ValueError("invalid observation")
        unit=row["unit"]
        if type(unit)is not str or unit not in TABLE[dim]:raise ValueError("unsupported or incompatible input unit")
        v,w=number(row["value"]),number(row["weight"])
        if w<0:raise ValueError("negative weight")
        a,b=TABLE[dim][unit]
        base=v*a+b
        if dim!="temperature_difference" and base<0:raise ValueError("invalid negative absolute measurement")
        converted=(base-tb)/ta;token=str(converted)
        # Preserve the original core's numeric token bound; never silently round.
        number(token)
        normalized.append({"input_value":row["value"],"input_unit":unit,"normalized_value":token,"weight":str(w)})
        core.append({"value":token,"weight":row["weight"]})
    serialized=json.dumps({"trim_each_tail":d["trim_each_tail"],"observations":core},sort_keys=True,separators=(",",":")).encode()
    result=trim_eval(serialized)
    if result["input_sha256"]!=sha(serialized):raise ValueError("core receipt mismatch")
    return {"schema":"saffron-unit-trim-v1","input_sha256":sha(raw),"core_source_sha256":PIN,"normalized_input_sha256":sha(serialized),"dimension":dim,"output_unit":target,"normalized_observations":normalized,"worksheet":result,"limitations":"Exact supplied units only; no implicit unit inference, rounding, hazardous use, forecast or sampling inference. Converted tokens must fit the pinned worksheet bounds."}
def main():
    try:out=evaluate(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,OSError,RecursionError) as e:print("Invalid input:",e,file=sys.stderr);return 2
    print(json.dumps(out,sort_keys=True,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
