"""Bounded decimal-to-binary summation diagnostic; no external dependencies."""
from fractions import Fraction
import hashlib,json,math,re,sys
LIMIT=65536
DECIMAL=re.compile(r"[+-]?[0-9]{1,18}(?:\.[0-9]{1,12})?\Z")

def unique(pairs):
    out={}
    for key,value in pairs:
        if key in out: raise ValueError("duplicate JSON field")
        out[key]=value
    return out

def parse(value):
    if type(value) is not str or not DECIMAL.fullmatch(value):
        raise ValueError("use signed decimal strings: 1–18 whole digits, 0–12 fractional")
    return Fraction(value)

def evaluate(raw):
    if len(raw)>LIMIT: raise ValueError("input exceeds 65536 bytes")
    data=json.loads(raw.decode("utf8"),object_pairs_hook=unique)
    if type(data) is not dict or set(data)!={"values","tolerance"}:
        raise ValueError("expected values and tolerance")
    values=data["values"]
    if type(values) is not list or not 1<=len(values)<=64:
        raise ValueError("expected 1–64 decimal strings")
    tol=parse(data["tolerance"])
    if tol<0: raise ValueError("negative tolerance")
    exact_values=[parse(v) for v in values]
    binary_values=[float(v) for v in exact_values]
    exact=sum(exact_values,Fraction())
    binary_exact=sum((Fraction.from_float(v) for v in binary_values),Fraction())
    naive=0.0
    for v in binary_values: naive+=v
    compensated=math.fsum(binary_values)
    def report(value):
        real=Fraction.from_float(value)
        error=abs(real-exact)
        return {"value":value,"absolute_error":str(error),"arithmetic_error_vs_binary_inputs":str(abs(real-binary_exact)),"within_tolerance":error<=tol}
    return {"schema":"saffron-sum-diagnostic-v1","input_sha256":hashlib.sha256(raw).hexdigest(),
            "exact_sum":str(exact),"exact_binary_input_sum":str(binary_exact),
            "input_representation_error":str(abs(binary_exact-exact)),"tolerance":str(tol),
            "naive":report(naive),"compensated":report(compensated)}

def main():
    try: out=evaluate(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,RecursionError) as exc:
        print(json.dumps({"error":str(exc)}));return 2
    print(json.dumps(out,indent=2,sort_keys=True));return 0
if __name__=="__main__": raise SystemExit(main())
