"""Independent known-support weighted receipt composition; synthetic input only."""
import copy, datetime, hashlib, json, platform
from fractions import Fraction
from duration_rollup import rollup, Refusal
from pathlib import Path
PIN="4e04b28b5c34d14d2d0516b074f6c08001ece295"
SOURCE=Path(__file__).with_name("duration_rollup.py")
def stamp(sec):
    return (datetime.datetime(2026,1,1,tzinfo=datetime.timezone.utc)+datetime.timedelta(seconds=sec)).isoformat().replace("+00:00","Z")
def stats(width,covered,count,integral):
    v=Fraction(integral)
    return dict(duration_seconds=width,covered_seconds=covered,uncovered_seconds=width-covered,interval_count=count,value_seconds=str(v),covered_duration_mean=str(v/covered) if covered else None)
rows=[(1,1,"1000000000000000000000000000000"),(99,1,"-999999999999999999999999999999"),(0,0,"0"),(7,2,"3/10")]
checks={k:True for k in ("covered_seconds_exact","interval_count_exact","value_seconds_exact","duration_partition_exact","no_overcoverage")}
def report(rows):
    bins=[dict(start=stamp(i*100),end=stamp((i+1)*100),**stats(100,c,n,v)) for i,(c,n,v) in enumerate(rows)]
    c=sum(x[0] for x in rows);n=sum(x[1] for x in rows);v=sum(Fraction(x[2]) for x in rows)
    return dict(target_seconds=100,value_semantics="constant",coverage_policy="report",bins=bins,summary=dict(**stats(100*len(rows),c,n,v),checks=checks))
r=report(rows);cases=[]
def positive(name,req,expected):
    actual=rollup(req)
    assert actual==expected,(name,actual,expected)
    cases.append(dict(id=name,input=req,expected=expected,actual=actual,status="PASS"))
    return actual
def expected_rollup(width,groups):
    out=[]
    for i,g in enumerate(groups):
        c=sum(x[0] for x in g);n=sum(x[1] for x in g);v=sum(Fraction(x[2]) for x in g)
        out.append(dict(start=stamp(i*width),end=stamp((i+1)*width),**stats(width,c,n,v)))
    return dict(target_seconds=width,value_semantics="constant",coverage_policy="report",bins=out,summary=r["summary"])
two=positive("coarsen-100-to-200",dict(report=r,target_seconds=200),expected_rollup(200,[rows[:2],rows[2:]]))
direct=positive("direct-100-to-400",dict(report=r,target_seconds=400),expected_rollup(400,[rows]))
positive("staged-200-to-400",dict(report=two,target_seconds=400),direct)
def negative(name,req,error):
    try: rollup(req)
    except Refusal as e:
        assert str(e)==error,(name,str(e),error)
        cases.append(dict(id=name,input=req,expected=error,actual=str(e),status="EXPECTED_REFUSAL"));return
    raise AssertionError(name)
bad=copy.deepcopy(r);bad["bins"][0]["covered_duration_mean"]="10000000000000000000000000000"
negative("wrong-total-duration-denominator",dict(report=bad,target_seconds=400),"mean_inconsistent")
bad=copy.deepcopy(r);bad["summary"]["value_seconds"]="0";bad["summary"]["covered_duration_mean"]="0"
negative("self-consistent-but-wrong-summary",dict(report=bad,target_seconds=400),"summary_inconsistent")
assert direct["summary"]["covered_duration_mean"]=="13/1070"
assert Fraction(13,10)/400 != Fraction(direct["summary"]["covered_duration_mean"])
print(json.dumps(dict(source_pin=PIN,source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),environment=platform.python_version(),cases=cases,counterfactual_wrong_total_duration_mean="13/4000",limitations="Synthetic known-support receipt composition; not raw reconstruction, runtime registration, or a weighted variance/quantile test."),sort_keys=True,indent=2))
