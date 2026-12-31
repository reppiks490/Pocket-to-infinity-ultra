"""Convert signed additive length/mass quantities exactly before conserved rounding."""
from fractions import Fraction as F
from pathlib import Path
import hashlib,json,sys
PIN="f8305ec7732e2bb3400d69f5869653213f1181f477f3eb075bece5ba084a9611"
TABLE={"length":("m",{"km":F(1000),"m":F(1),"cm":F(1,100),"mm":F(1,1000),"in":F(127,5000)}),"mass":("kg",{"kg":F(1),"g":F(1,1000),"mg":F(1,1000000)})}
def sha(b):return hashlib.sha256(b).hexdigest()
def fail():raise ValueError("unsupported dimension, unit or exact normalized precision")
def evaluate(raw):
    if len(raw)>65536:fail()
    dep=Path(__file__).resolve().with_name("round_rows.py")
    if sha(dep.read_bytes())!=PIN:fail()
    from round_rows import evaluate as calc,unique,NUMBER,fixed
    a=json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _:fail())
    if type(a)is not dict or set(a)!={"dimension","scale","mode","rows"}:fail()
    dim=a["dimension"]
    if type(dim)is not str or dim not in TABLE or type(a["rows"])is not list or not 1<=len(a["rows"])<=512:fail()
    target,units=TABLE[dim];norm=[];core=[]
    for r in a["rows"]:
        if type(r)is not dict or set(r)!={"id","value","unit"}:fail()
        v,u=r["value"],r["unit"]
        if type(v)is not str or not NUMBER.fullmatch(v) or type(u)is not str or u not in units:fail()
        x=F(v)*units[u]
        scaled=x*10**8
        if scaled.denominator!=1:fail()
        token=fixed(int(scaled),8).rstrip("0").rstrip(".")
        if not NUMBER.fullmatch(token):fail()
        norm.append({"id":r["id"],"original_value":v,"input_unit":u,"normalized_value":token})
        core.append({"id":r["id"],"value":token})
    b=json.dumps({"scale":a["scale"],"mode":a["mode"],"rows":core},sort_keys=True,separators=(",",":")).encode()
    result=calc(b)
    if result["input_sha256"]!=sha(b):fail()
    return {"dimension":dim,"output_unit":target,"input_sha256":sha(raw),"normalized_input_sha256":sha(b),"normalized_rows":norm,"rounding":result,"scope":"Signed additive quantities/adjustments only, no absolute temperatures; exact normalization without pre-rounding."}
def main():
    try:print(json.dumps(evaluate(sys.stdin.buffer.read(65537)),sort_keys=True,indent=2))
    except (ValueError,TypeError,UnicodeError,OSError,RecursionError):print("Invalid unit rounding worksheet",file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
