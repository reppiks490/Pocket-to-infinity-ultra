"""Independent exact linear-weight variance propagation, not sample variance."""
import hashlib,json,platform
from pathlib import Path
from fractions import Fraction
from covariance_input import calculate as bridge
from multi import calculate as propagate
D=[1,0,0,0,0,0,0];Z=[0]*7
def spec(rho,left=".75",right=".25"):
    return dict(inputs=[dict(name=n,dimension=D,standard_uncertainty="2") for n in ("x","y")],outputs=[dict(name="weighted",dimension=D,sensitivities=[dict(value=left,dimension=Z),dict(value=right,dimension=Z)]),dict(name="contrast",dimension=D,sensitivities=[dict(value="1",dimension=Z),dict(value="-1",dimension=Z)])],correlations=[["1",rho],[rho,"1"]])
cases=[]
def run(id,q,expected,rank):
    b=bridge(q);assert b["multi_request"] is not None and not b["bridge_refusals"]
    r=propagate(b["multi_request"]);assert r["covariance_exact"]==expected and r["output_covariance_rank"]==rank
    assert r["covariance_dimensions"]==[[[2,0,0,0,0,0,0]]*2]*2
    cases.append(dict(id=id,input=q,expected=dict(covariance_exact=expected,rank=rank),actual=dict(covariance_exact=r["covariance_exact"],rank=r["output_covariance_rank"]),bridge=b["multi_request"],status="PASS"))
run("perfect-negative",spec("-1"),[["1/1","4/1"],["4/1","16/1"]],1)
run("independent",spec("0"),[["5/2","2/1"],["2/1","8/1"]],2)
run("perfect-positive",spec("1"),[["4/1","0/1"],["0/1","0/1"]],1)
run("equal-weight-perfect-negative-cancellation",spec("-1",".5",".5"),[["0/1","0/1"],["0/1","16/1"]],1)
bad=spec("1.01")
try:bridge(bad)
except ValueError as e:
    assert str(e)=="correlation_bounds"
    cases.append(dict(id="out-of-range-correlation",input=bad,expected="correlation_bounds",actual=str(e),status="EXPECTED_REFUSAL"))
else:raise AssertionError("invalid rho accepted")
assert Fraction(5,2)!=Fraction(1) and Fraction(5,2)!=Fraction(4)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
print(json.dumps(dict(source_pin="f8dded9dbf869d1a52f576d7aed6b15d4901edd5",source_sha256=sha("covariance_input.py"),dependency_sha256=sha("multi.py"),python=platform.python_version(),cases=cases,counterfactual="Dropping correlation always predicts 5/2 variance and misses exact 1 or 4 and equal-weight cancellation.",limits="Variance of a linear weighted combination with declared covariance, not sample weighted variance, quantiles, calibrated uncertainty or native/deployed."),sort_keys=True,indent=2))
