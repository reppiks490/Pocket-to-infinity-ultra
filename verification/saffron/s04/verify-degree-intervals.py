"""Exact degree-day interval controls for supplied synthetic temperatures."""
import hashlib,json,platform
from pathlib import Path
from fractions import Fraction
from degree_days import compare
def row(date,lo,hi):return dict(date=date,min_millicelsius=lo,max_millicelsius=hi)
rows=[row("2028-02-28",17000,18000),row("2028-02-29",18000,18001),row("2028-03-01",18000,18000),row("2028-03-03",19000,21000)]
want=[(1000,0),(0,1),(0,0),(0,4000)]
cases=[]
def positive(id,base,rows,expected_pairs):
    q=dict(base_millicelsius=base,days=rows);actual=compare(q)
    expected=dict(days=[dict(date=r["date"],heating_numerator=h,cooling_numerator=c) for r,(h,c) in zip(rows,expected_pairs)],observed_days=len(rows),heating_numerator=sum(h for h,c in expected_pairs),cooling_numerator=sum(c for h,c in expected_pairs),denominator=2000,unit="Celsius degree-days",method="daily min/max midpoint; supplied dates only")
    assert actual==expected,(id,actual,expected)
    # Independent fraction oracle in degrees Fahrenheit, then compare interval scaling 9/5.
    for r,(h,c) in zip(rows,expected_pairs):
        mid_f=(Fraction(r["min_millicelsius"]+r["max_millicelsius"],2000)*Fraction(9,5)+32)
        base_f=Fraction(base,1000)*Fraction(9,5)+32
        assert Fraction(h,2000)*Fraction(9,5)==max(0,base_f-mid_f)
        assert Fraction(c,2000)*Fraction(9,5)==max(0,mid_f-base_f)
    cases.append(dict(id=id,input=q,expected=expected,actual=actual,status="PASS"))
positive("half-millicelsius-and-supplied-days",18000,rows,want)
positive("common-temperature-offset",0,[row(r["date"],r["min_millicelsius"]-18000,r["max_millicelsius"]-18000) for r in rows],want)
positive("exact-unit-bound",100000,[row("2028-01-01",-100000,-100000)],[(400000,0)])
def refuse(id,base,rows):
    q=dict(base_millicelsius=base,days=rows)
    try:compare(q)
    except ValueError:cases.append(dict(id=id,input=q,expected="refusal",actual="refusal",status="EXPECTED_REFUSAL"));return
    raise AssertionError(id)
refuse("reversed-min-max",0,[row("2028-01-01",1,0)])
refuse("temperature-range",0,[row("2028-01-01",-100001,0)])
refuse("ambiguous-fractional-input",0,[row("2028-01-01",0,0.5)])
assert Fraction(1,2000)!=0 and Fraction(1,2000)*Fraction(9,5)==Fraction(9,10000)
print(json.dumps(dict(source_pin="cc78729e3a1dcd5bb3c5c6e78f1748e18c25dcb6",source_sha256=hashlib.sha256(Path("degree_days.py").read_bytes()).hexdigest(),python=platform.python_version(),cases=cases,negative_control="Premature integer midpoint loses 1/2000 Celsius degree-day; applying +32 to differences is wrong.",limits="Supplied daily min/max midpoint, not full-day temperature integral, real weather, or native/deployed."),sort_keys=True,indent=2))
