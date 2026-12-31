"""Exact maximum-vector and representability controls for v12 norm source."""
import hashlib,json,sys,subprocess,math
from pathlib import Path
from fractions import Fraction as F
root=Path(sys.argv[1]).resolve()
pin="921ff1585a9dfb2202f5ffa25348c2554fcf993cb5e598608813409550d20ad5"
assert hashlib.sha256((root/"saffron_norm_diagnostic.py").read_bytes()).hexdigest()==pin
def run(vals,tol="1e-14",success=True):
    inp=json.dumps({"values":vals,"relative_squared_tolerance":tol},separators=(",",":")).encode()
    p=subprocess.run([sys.executable,str(root/"saffron_norm_diagnostic.py")],input=inp,capture_output=True)
    assert p.returncode==(0 if success else 2),p.stdout
    r=json.loads(p.stdout)
    if success:assert r["input_sha256"]==hashlib.sha256(inp).hexdigest()
    return r
cases=[]
for label,vals,naive,stable in [
    ("mixed max width",["3e300","4e300","1e-300","-1e-300"]*8,False,True),
    ("tiny max width",["3e-300","4e-300","1e-300","-1e-300"]*8,False,True),
    ("representable near max",["10000000e300"]*32,False,True),
    ("true output overflow",["100000000e300"]*32,False,False)]:
    expected=sum(F(v)**2 for v in vals)
    q=run(vals)
    assert F(q["exact_squared_norm"])==expected
    assert q["naive"]["within_tolerance"]==naive and q["stable"]["within_tolerance"]==stable
    rev=run(list(reversed(vals)));assert rev["exact_squared_norm"]==q["exact_squared_norm"]
    for key in ("naive","stable"):
        if q[key]["value"] is None:assert q[key]["relative_squared_error"] is None
        else:
            exact_error=abs(F.from_float(q[key]["value"])**2-expected)/expected
            assert F(q[key]["relative_squared_error"])==exact_error
        assert rev[key]==q[key]
    if label=="true output overflow":assert q["stable"]["value"] is None and q["stable"]["status"]=="nonfinite result"
    if label=="tiny max width":assert q["naive"]["value"]==0
    cases.append({"case":label,"values":vals,"exact_reference":str(expected),"naive":q["naive"],"stable":q["stable"],"reversed_exact":True})
assert run(["1e-300"]*33,success=False)["error"]=="expected 1–32 values"
overflow=run(["999999999999999999e300"],success=False)
assert "float" in overflow["error"]
print(json.dumps({"schema":"saffron-v12-max-norm-representability-v1","source_commit":"a353303aa621969524b840c0998b0d26e821f20d","source_sha256":pin,"cases":cases,"refusals":2,"grade":"actual isolated reviewed v12 source only","limitations":"Numerical diagnostics not a host invocation or deployment; stable finite value cannot represent a mathematical norm beyond float range."},indent=2,sort_keys=True))
