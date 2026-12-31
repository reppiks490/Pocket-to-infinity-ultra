"""S06 explicit supplied calendar on Gregorian boundaries, no external calendars."""
import hashlib,json,platform
from pathlib import Path
from business_day_plan import plan
PIN="985b44ab54d5df85b2e2cb5daa979f5ab4a6652f"
cases=[]
def run(name,start,end,n,expected,holidays=(),week=(1,2,3,4,5,6,7)):
    req=dict(start=start,end=end,workweek=list(week),holidays=list(holidays),tasks=[dict(id="A",days=n,predecessors=[])])
    try:
        r=plan(req);row=r["tasks"][0]
        actual=dict(first=r["first_workday"],last=r["project_last_workday"],duration=r["project_workdays"],slack=row["slack_workdays"])
    except ValueError as e:actual="invalid_date" if "day is out of range" in str(e) or "year 0" in str(e) else str(e)
    exp=expected if isinstance(expected,str) else dict(first=expected[0],last=expected[1],duration=n,slack=0)
    assert actual==exp,(name,actual,exp)
    cases.append(dict(id=name,input=req,expected=exp,actual=actual,status="refused_as_expected" if isinstance(exp,str) else "pass"))
run("low-year","0001-01-01","0001-01-01",1,("0001-01-01","0001-01-01"),week=(1,))
run("high-year","9999-12-31","9999-12-31",1,("9999-12-31","9999-12-31"),week=(5,))
run("non-leap-century","1900-02-28","1900-03-01",2,("1900-02-28","1900-03-01"))
run("leap-century","2000-02-28","2000-03-01",3,("2000-02-28","2000-03-01"))
run("leap-day-excluded","2000-02-28","2000-03-01",2,("2000-02-28","2000-03-01"),holidays=("2000-02-29",))
run("nonstandard-week","2000-02-26","2000-03-01",2,("2000-02-26","2000-02-27"),week=(6,7))
run("invalid-century-day","1900-02-29","1900-03-01",1,"invalid_date")
run("year-zero","0000-01-01","0000-01-02",1,"invalid_date")
run("nonleap-too-long","1900-02-28","1900-03-01",3,"insufficient workdays within horizon")
run("holiday-exhausts-horizon","2000-02-29","2000-02-29",1,"insufficient workdays within horizon",holidays=("2000-02-29",))
# Wrong divisible-by-four leap rule would supply a third day in 1900.
assert cases[8]["actual"]=="insufficient workdays within horizon"
print(json.dumps(dict(source_commit=PIN,source_path="portable_pepe/p06/business_day_plan/business_day_plan.py",source_sha256=hashlib.sha256(Path("business_day_plan.py").read_bytes()).hexdigest(),runtime=platform.python_version(),grade="actual isolated",cases=cases,negative_control=dict(wrong_1900_workdays=3,actual="insufficient workdays within horizon",detected=True),limitations="Gregorian supplied inclusive workday horizon only; no actual holiday law, timezones, calendar write, resource guarantee, native invocation or deployment."),sort_keys=True,indent=2))
