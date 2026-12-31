"""Gregorian coverage and ordering boundaries of supplied-day degree totals."""
import hashlib,json,platform
from pathlib import Path
from degree_days import compare
def rows(ds):return [dict(date=d,min_millicelsius=-1000,max_millicelsius=-1000) for d in ds]
def request(ds):return dict(base_millicelsius=0,days=rows(ds))
def digest(q):return hashlib.sha256(json.dumps(q,sort_keys=True,separators=(",",":")).encode()).hexdigest()
cases=[]
def positive(id,ds,generator=None):
    q=request(ds);r=compare(q)
    expected=dict(days=[dict(date=d,heating_numerator=2000,cooling_numerator=0) for d in ds],observed_days=len(ds),heating_numerator=2000*len(ds),cooling_numerator=0,denominator=2000,unit="Celsius degree-days",method="daily min/max midpoint; supplied dates only")
    assert r==expected
    actual={k:r[k] for k in ("observed_days","heating_numerator","cooling_numerator","denominator","unit","method")}
    cases.append(dict(id=id,input=generator or q,input_sha256=digest(q),expected={k:expected[k] for k in actual},actual=actual,output_sha256=digest(r),status="PASS"))
def refuse(id,ds,generator=None):
    q=request(ds)
    try:compare(q)
    except ValueError:cases.append(dict(id=id,input=generator or q,input_sha256=digest(q),expected="refusal",actual="refusal",status="EXPECTED_REFUSAL"));return
    raise AssertionError(id)
# Explicit Gregorian month lengths for a 400-divisible century, no datetime oracle.
full=[f"2000-{m:02d}-{d:02d}" for m,n in enumerate([31,29,31,30,31,30,31,31,30,31,30,31],1) for d in range(1,n+1)]
assert len(full)==366 and full[59]=="2000-02-29" and full[-1]=="2000-12-31"
positive("leap-century-366-day-bound",full,dict(year=2000,month_lengths=[31,29,31,30,31,30,31,31,30,31,30,31],temperature_millicelsius=-1000,base=0))
positive("nonconsecutive-century-days",["1900-02-28","1900-03-02","2000-02-29","2100-03-01"])
positive("proleptic-endpoints",["0001-01-01","9999-12-31"])
refuse("367-observations",full+["2001-01-01"],dict(year=2000,month_lengths=[31,29,31,30,31,30,31,31,30,31,30,31],plus="2001-01-01",temperature_millicelsius=-1000,base=0))
refuse("1900-not-leap",["1900-02-29"])
refuse("2100-not-leap",["2100-02-29"])
refuse("duplicate-date",["2000-02-29","2000-02-29"])
refuse("reverse-across-year",["2001-01-01","2000-12-31"])
refuse("noncanonical-iso",["2000-2-29"])
print(json.dumps(dict(source_pin="cc78729e3a1dcd5bb3c5c6e78f1748e18c25dcb6",source_sha256=hashlib.sha256(Path("degree_days.py").read_bytes()).hexdigest(),python=platform.python_version(),cases=cases,negative_control="Calendar span is not denominator: sparse century labels are four supplied observations, not elapsed daily coverage.",limits="Calendar dates only with fixed supplied values; no actual weather, timezone durations, imputation or native deployment."),sort_keys=True,indent=2))
