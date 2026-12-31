"""Independent integer allocation rounding oracle, synthetic values only."""
from fractions import Fraction
from itertools import product
from pathlib import Path
import hashlib,json,platform
from integer_apportion import apportion
cases=[]
def exhaustive(total,w):
    exact=[Fraction(total*x,sum(w)) for x in w]
    # Independent enumeration: minimize squared deviation with lexicographic input-order ties.
    opts=(a for a in product(range(total+1),repeat=len(w)) if sum(a)==total)
    return list(min(opts,key=lambda a:(sum((x-y)**2 for x,y in zip(a,exact)),tuple(-x for x in a))))
def positive(id,total,w,want):
    q=dict(units=total,weights=w);actual=apportion(q)
    assert actual["allocations"]==want and sum(want)==total
    for a,weight in zip(want,w):
        assert abs(Fraction(total*weight,sum(w))-a)<1
    cases.append(dict(id=id,input=q,expected=want,actual=actual,status="PASS"))
for id,total,w in [("one-third-conservation",1,[1,1,1]),("half-tie-input-order",3,[1,1]),("zero-weight-and-mixed-quota",7,[0,2,3,1]),("scale-invariance",7,[0,200,300,100]),("zero-units",0,[1,0,2])]:
    positive(id,total,w,exhaustive(total,w))
assert sum(round(Fraction(1,3)) for _ in range(3))==0
# Find a fixed near-equal quota remainder case via an independent exact comparison.
T=999999999;W=[999999997,1000000000,999999999]
q=[Fraction(T*x,sum(W)) for x in W]
candidates=[list(a) for a in product(*[(v.numerator//v.denominator,v.numerator//v.denominator+1) for v in q]) if sum(a)==T]
want=min(candidates,key=lambda a:(sum((x-y)**2 for x,y in zip(a,q)),tuple(-x for x in a)))
positive("billion-unit-near-tie",T,W,want)
def refuse(id,total,w):
    q=dict(units=total,weights=w)
    try:apportion(q)
    except ValueError:cases.append(dict(id=id,input=q,expected="refusal",actual="refusal",status="EXPECTED_REFUSAL"));return
    raise AssertionError(id)
refuse("all-zero-weight",10,[0,0])
refuse("negative-unit",-1,[1])
refuse("boolean-weight",1,[True])
print(json.dumps(dict(source_pin="cc78729e3a1dcd5bb3c5c6e78f1748e18c25dcb6",source_sha256=hashlib.sha256(Path("integer_apportion.py").read_bytes()).hexdigest(),python=platform.python_version(),cases=cases,oracle="Enumerated feasible small allocations and minimized exact squared quota deviations, lexicographically maximizing earlier allocation on ties; large case enumerates quota-adjacent candidates.",negative_control="Independent half-even rounds 1/3+1/3+1/3 to 0 rather than one indivisible unit",large_exact_quotas=[str(v) for v in q],limits="Nonnegative indivisible units only, not signed decimal mode, spreadsheet application, native or deployed."),indent=2,sort_keys=True))
