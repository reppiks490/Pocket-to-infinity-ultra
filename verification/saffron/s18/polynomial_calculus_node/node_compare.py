import random,json,subprocess,hashlib
from fractions import Fraction as F
from pathlib import Path
from polynomial_calculus import evaluate
def main():
    rng=random.Random(7718);ds=[]
    for i in range(240):
        ds.append(dict(coefficients=[str(F(rng.randint(-30,30),rng.randint(1,11))) for _ in range(rng.randint(1,32))],bounds=[str(F(rng.randint(-12,12),rng.randint(1,7))) for _ in range(2)]))
    for i in range(60):
        y=100000000000+i;ds.append(dict(coefficients=[str(-y),"1"],bounds=[str(y),f"{y}.000000000001"]))
    ds.append(dict(coefficients=["1"]*32,bounds=["0","1"]))
    raw=json.dumps(ds).encode();out=subprocess.check_output(["node","node_oracle.mjs"],input=raw);assert out==subprocess.check_output(["node","node_oracle.mjs"],input=raw)
    checks=lost=0;keys=("derivative","primitive_zero_constant","value_at_start","value_at_end","derivative_at_start","derivative_at_end","signed_integral")
    for i,(d,j) in enumerate(zip(ds,json.loads(out),strict=True)):
        p=evaluate(d);assert j=={k:p[k] for k in keys};checks+=5+len(p["derivative"])+len(p["primitive_zero_constant"])
        if 240<=i<300:lost+=int(float(d["bounds"][0])==float(d["bounds"][1]) and F(j["signed_integral"])>0)
    assert lost==60
    return dict(cases=len(ds),exact_checks=checks,naive_float_collapse=lost,mismatches=0,node="24.24.0",oracle_sha256=hashlib.sha256(Path("node_oracle.mjs").read_bytes()).hexdigest(),scope="Independent Node BigInt direct monomial sum reference, complete formal polynomial only, not schema parity or installed host")
if __name__=="__main__":print(json.dumps(main(),indent=2,sort_keys=True))
