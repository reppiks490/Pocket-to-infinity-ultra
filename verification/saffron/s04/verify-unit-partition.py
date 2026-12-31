"""S04 independent exact context/unit partition check. Python stdlib only."""
import hashlib,json,platform,sys
from pathlib import Path
from itertools import combinations
from decimal import Decimal
from reconcile import audit
PIN="d96e8ebdf084be8aaf87b2188ba7153c61dd2775"
def row(src,unit,value,rev="r1",start="2026-01-01T00:00:00Z",end="2026-01-02T00:00:00Z"):
    return dict(measurement_id="length",window_start=start,window_end=end,unit=unit,source_id=src,revision_id=rev,value=value)
def project(result):
    return {g["unit"]+"|"+g["window_end"]:[g["source_count"],g["comparable"],g["cross_source_spread"],g["tolerance_disagreement"],g["revision_conflict"]] for g in result["groups"]}
rows=[row("A","m","1"),row("B","m","1.01"),row("C","cm","100"),row("D","cm","101"),row("E"," m","1"),row("F","M","1"),row("G","m","1",end="2026-01-03T00:00:00Z")]
end="|2026-01-02T00:00:00Z"
expected={"m"+end:[2,True,"0.01",False,False],"cm"+end:[2,True,"1",True,False]," m"+end:[1,False,None,None,False],"M"+end:[1,False,None,None,False],"m|2026-01-03T00:00:00Z":[1,False,None,None,False]}
cases=[]
def check(name,claims,tol,expect):
    spec=dict(claims=claims,tolerance=tol)
    actual=project(audit(spec))
    assert actual==expect,(name,actual,expect)
    cases.append(dict(id=name,input=spec,expected=expect,actual=actual,status="pass"))
check("unit-and-window-partition",rows,"0.01",expected)
check("reverse-input",rows[::-1],"0.01",expected)
check("both-unit-labels-closed-boundary",rows,"1",{**expected,"cm"+end:[2,True,"1",False,False]})
# Convert explicitly before comparison using independent Decimal oracle.
converted=[{**r,"unit":"m","value":str(Decimal(r["value"])/100)} for r in rows if r["unit"]=="cm"]
check("explicit-conversion-before-audit",rows[:2]+converted,"0.01",{"m"+end:[4,True,"0.01",False,False]})
# Wrong unit collapse would make raw centimeter/metre inputs appear to disagree.
collapsed=[{**r,"unit":"m"} for r in rows[:4]]
wrong=project(audit(dict(claims=collapsed,tolerance="0.01")))
assert wrong!={"m"+end:[4,True,"0.01",False,False]}
assert wrong["m"+end][2]=="100"
for bad in ("",None):
    spec=dict(claims=[row("A",bad,"1")],tolerance="0")
    try:audit(spec)
    except ValueError as e:
        assert str(e)=="invalid_label"
        cases.append(dict(id="refuse-"+repr(bad),input=spec,expected="invalid_label",actual=str(e),status="refused_as_expected"))
    else:raise AssertionError("blank/null unit accepted")
print(json.dumps(dict(source_commit=PIN,source_path="portable_pepe/native_data/reconcile.py",source_sha256=hashlib.sha256(Path("reconcile.py").read_bytes()).hexdigest(),runtime=platform.python_version(),grade="actual isolated",cases=cases,negative_control=dict(input=collapsed,actual=wrong,expected_correct="0.01 spread after explicit conversion",detected=True),limitations="Exact label partition not a units ontology; tolerance applies independently in each label; no native invocation, deployment or source authenticity."),ensure_ascii=True,sort_keys=True,indent=2))
