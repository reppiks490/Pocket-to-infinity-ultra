"""Independent synthetic missingness stratum-rate and reversal oracle."""
import copy,hashlib,json,platform
from fractions import Fraction
from pathlib import Path
from portable_lattice.l06.strata.stratum_audit import audit
def side(id,rows):return dict(stratum_id=id,rows=rows)
def w(id,n):return dict(stratum_id=id,weight=n)
def q(b,a,weights):return dict(columns=["x"],before=b,after=a,weights=weights)
before=[side("A",[{}, {}, {"x":None},{"x":0}]),side("B",[{"x":False}])]
after=[side("A",[{"x":None}]),side("B",[{},{"x":""},{"x":0},{"x":False}])]
req=q(before,after,[w("A",1),w("B",1)])
def r(s):return None if s is None else dict(numerator=Fraction(s).numerator,denominator=Fraction(s).denominator)
def pair(b,a,d):return dict(before=r(b),after=r(a),direction=d)
def metric(pb,pa,pd,sb,sa,sd,rev):return dict(pooled=pair(pb,pa,pd),standardized=pair(sb,sa,sd),true_reversal=rev)
want={"absent":metric("2/5","1/5","decreased","1/4","1/8","decreased",False),"null":metric("1/5","1/5","unchanged","1/8","1/2","increased",False),"observed":metric("2/5","3/5","increased","5/8","3/8","decreased",True),"unobserved":metric("3/5","2/5","decreased","3/8","5/8","increased",True)}
cases=[]
def check(id,q,expected,available=True):
    a=audit(**q);got=a["columns"][0]["metrics"]
    assert got==expected,(id,got,expected)
    assert a["standardization_available"]==available and a["causal_effect_verified"] is False
    cases.append(dict(id=id,input=q,expected=expected,actual=got,standardization_available=available,conservation=a["conservation"],status="PASS"))
check("pooled-reversal-fixed-weights",req,want)
check("stratum-order-invariance",q(before[::-1],after[::-1],[w("B",1),w("A",1)]),want)
check("empty-zero-weight-does-not-poison",q(before+[side("C",[])],after+[side("C",[])],[w("A",1),w("B",1),w("C",0)]),want)
unavailable={k:dict(pooled=v["pooled"],standardized=pair(None,None,"unavailable"),true_reversal=None) for k,v in want.items()}
check("empty-positive-weight-unavailable",q(before+[side("C",[])],after+[side("C",[])],[w("A",1),w("B",1),w("C",1)]),unavailable,False)
def refuse(id,req):
    try:audit(**req)
    except ValueError:cases.append(dict(id=id,input=req,expected="refusal",actual="refusal",status="EXPECTED_REFUSAL"));return
    raise AssertionError(id)
refuse("missing-weight-stratum",q(before,after,[w("A",1)]))
refuse("zero-reference-total",q(before,after,[w("A",0),w("B",0)]))
assert Fraction(3,5)>Fraction(2,5) and Fraction(3,8)<Fraction(5,8)
def sha(x):return hashlib.sha256(Path(x).read_bytes()).hexdigest()
print(json.dumps(dict(source_pin="a4024b5a22f3b408e86e6ea65b172b8ba6fadd74",source_sha256=sha("portable_lattice/l06/strata/stratum_audit.py"),dependency_sha256=sha("portable_lattice/l06/missingness.py"),python=platform.python_version(),cases=cases,negative_control="Pooled unobserved falls 3/5 to 2/5, fixed equal-stratum standardized rises 3/8 to 5/8. No imputation or causal inference.",limits="Supplied synthetic snapshots only, not real missingness mechanism or causal effect."),sort_keys=True,indent=2))
